import re
from datetime import datetime

from flask import (
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_babel import gettext as _

from splent_io.splent_feature_events import events_bp
from splent_io.splent_feature_events.models import Event
from splent_framework.db import db
from splent_framework.decorators.decorators import has_role, role_required
from splent_framework.rich_text import is_safe_url
from splent_framework.services.service_locator import service_proxy
from splent_framework.settings.settings_schema import get_config

# Only the panel's accounts manage events (the admin dashboard's roles).
PANEL_ROLES = ("admin", "staff")

events_service = service_proxy("EventsService")


# =====================================================================
# PUBLIC
# =====================================================================
@events_bp.route("/events", methods=["GET"])
def index():
    events = events_service.list_published()
    # Whether yesterday's programme still belongs on the page is editorial,
    # so it is read at request time through the declarative settings (panel
    # value first, EVENTS_SHOW_PAST second, on by default).
    if not get_config("events").get("show_past", True):
        today = events_service.today()
        events = [e for e in events if not events_service.is_past(e, today)]
    return render_template("events/list.html", events=events)


@events_bp.route("/events/<slug>", methods=["GET"])
def detail(slug):
    event = events_service.get_by_slug(slug)
    # A draft stays off the public site, as on the list. The accounts that
    # open the panel's event screens still open it here to check it before
    # publishing, told that it is one. Asking with the admin endpoint makes
    # the preview follow an access policy another feature registers for
    # those screens, and the slug in view_args lets that policy decide for
    # each event. The notice is flashed for the shell to show, so it stays
    # when a refinement overrides the detail template.
    if event is None or not (
        event.published
        or has_role(
            *PANEL_ROLES, endpoint="events.admin_index", view_args={"slug": slug}
        )
    ):
        abort(404)
    if not event.published:
        flash(_("This event is a draft and is not visible to the public."), "warning")
    return render_template(
        "events/detail.html",
        event=event,
        speaker_profile=events_service.speaker_profile(event),
    )


# =====================================================================
# ADMIN — domain-specific management (the "plugin" screen)
# =====================================================================
# Known kinds shown first in the grouped list and offered in the form.
from splent_io.splent_feature_events.kinds import KNOWN_KINDS  # noqa: E402


def _slugify(value):
    base = re.sub(r"[^a-z0-9]+", "-", (value or "").lower()).strip("-")
    return base or "event"


def _unique_slug(title, exclude_id=None):
    base = _slugify(title)
    slug, i = base, 2
    while True:
        q = Event.query.filter_by(slug=slug)
        if exclude_id:
            q = q.filter(Event.id != exclude_id)
        if not q.first():
            return slug
        slug, i = f"{base}-{i}", i + 1


def _ordered_groups():
    """All events (incl. drafts) grouped by kind; known kinds first, extras after."""
    grouped = {}
    for e in Event.query.order_by(
        Event.order.asc(), Event.starts_at.asc(), Event.title.asc()
    ).all():
        grouped.setdefault(e.kind or "talk", []).append(e)
    ordered = {g: grouped.pop(g) for g in KNOWN_KINDS if g in grouped}
    ordered.update(grouped)
    return ordered


def _known_groups():
    existing = [g[0] for g in db.session.query(Event.kind).distinct().all() if g[0]]
    seen, out = set(), []
    for g in KNOWN_KINDS + existing:
        if g and g not in seen:
            seen.add(g)
            out.append(g)
    return out


def _form_to_data(form):
    """Map the submitted form to the Event columns.

    Iterates the model's columns so the admin form adapts automatically to
    whatever fields the model exposes, including the ones a refinement layers
    on (the editions feature adds ``edition_id``). Only columns present in
    the form are set; checkboxes are read by presence.
    """
    data = {}
    for col in Event.__table__.columns:
        name = col.name
        if name in ("id", "slug"):
            continue
        ctype = col.type
        if isinstance(ctype, db.Boolean):
            data[name] = name in form
        elif name in form:
            raw = form.get(name)
            if isinstance(ctype, db.DateTime):
                data[name] = _parse_dt(raw)
            elif isinstance(ctype, db.Integer):
                raw = (raw or "").strip()
                if raw:
                    data[name] = int(raw)
                elif col.default is not None and col.default.is_scalar:
                    data[name] = col.default.arg
                else:
                    data[name] = None
            else:
                data[name] = (raw or "").strip()
    data["kind"] = data.get("kind") or "talk"
    data.setdefault("title", "")
    return data


def _parse_dt(value):
    value = (value or "").strip()
    if not value:
        return None
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def _address_errors(data):
    """Why the addresses among *data*, the form's values, cannot be stored.

    The image goes into the src of an img and the link into the href of
    the event page's "More info" button, so each must be an address
    is_safe_url accepts: http, https, mailto or a path on this site. A
    javascript: or data: address would run in the browser of whoever opens
    the page or clicks the button.
    """
    errors = []
    if not is_safe_url(data.get("image")):
        errors.append(
            _(
                "The image address must start with http:// or https://, or be a "
                "path on this site."
            )
        )
    if not is_safe_url(data.get("link")):
        errors.append(
            _(
                "The link address must start with http://, https:// or mailto:, "
                "or be a path on this site."
            )
        )
    return errors


def _form(event, typed=None):
    """The form adding an event, or editing *event* when given, filled from
    *typed*, what a refused save sent, when given, and otherwise from what
    is stored."""
    return render_template(
        "events/admin/form.html",
        event=event,
        known_groups=_known_groups(),
        typed=typed,
    )


def _refused(event, errors):
    """The form again, for a save that changed nothing: *errors* flashed
    above it and what was typed still in it, so nothing has to be typed a
    second time."""
    for error in errors:
        flash(error, "danger")
    return _form(event, typed=request.form), 400


def _may(endpoint, event=None):
    """Whether the account may open *endpoint*, for *event* when given.

    Asked as role_required asks it, with the endpoint, so an access policy
    another feature registers for that screen answers here too, and the
    event in view_args lets that policy answer for each row of the list.
    A button is then offered to exactly the accounts its screen lets in.
    """
    return has_role(
        *PANEL_ROLES,
        endpoint=endpoint,
        view_args={"event_id": event.id} if event is not None else None,
    )


@events_bp.route("/admin/events", methods=["GET"])
@role_required(*PANEL_ROLES)
def admin_index():
    return render_template(
        "events/admin/list.html",
        groups=_ordered_groups(),
        known_groups=_known_groups(),
        may_add=_may("events.admin_new"),
        may=_may,
    )


@events_bp.route("/admin/events/new", methods=["GET", "POST"])
@role_required(*PANEL_ROLES)
def admin_new():
    if request.method == "POST":
        data = _form_to_data(request.form)
        if not data["title"]:
            flash("Title is required.", "danger")
            return redirect(url_for("events.admin_new"))
        errors = _address_errors(data)
        if errors:
            return _refused(None, errors)
        data["slug"] = _unique_slug(data["title"])
        db.session.add(Event(**data))
        db.session.commit()
        flash(f"Added {data['title']}.", "success")
        return redirect(url_for("events.admin_index"))
    return _form(None)


@events_bp.route("/admin/events/<int:event_id>/edit", methods=["GET", "POST"])
@role_required(*PANEL_ROLES)
def admin_edit(event_id):
    event = Event.query.get_or_404(event_id)
    if request.method == "POST":
        data = _form_to_data(request.form)
        if not data["title"]:
            flash("Title is required.", "danger")
            return redirect(url_for("events.admin_edit", event_id=event_id))
        # Checked before anything changes, so a refused address leaves the
        # whole event as it was.
        errors = _address_errors(data)
        if errors:
            return _refused(event, errors)
        if data["title"] != event.title:
            data["slug"] = _unique_slug(data["title"], exclude_id=event.id)
        for key, value in data.items():
            setattr(event, key, value)
        db.session.commit()
        flash(f"Updated {event.title}.", "success")
        return redirect(url_for("events.admin_index"))
    return _form(event)


@events_bp.route("/admin/events/<int:event_id>/move", methods=["POST"])
@role_required(*PANEL_ROLES)
def admin_move(event_id):
    event = Event.query.get_or_404(event_id)
    new_group = (request.form.get("group") or "").strip()
    if new_group and new_group != event.kind:
        event.kind = new_group
        db.session.commit()
        flash(f"Moved {event.title} to {new_group}.", "success")
    return redirect(url_for("events.admin_index"))


@events_bp.route("/admin/events/<int:event_id>/delete", methods=["POST"])
@role_required(*PANEL_ROLES)
def admin_delete(event_id):
    event = Event.query.get_or_404(event_id)
    title = event.title
    db.session.delete(event)
    db.session.commit()
    flash(f"Removed {title}.", "success")
    return redirect(url_for("events.admin_index"))
