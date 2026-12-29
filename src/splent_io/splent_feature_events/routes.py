from datetime import datetime

from flask import render_template
from flask_babel import gettext as _

from splent_io.splent_feature_events import events_bp
from splent_io.splent_feature_events.kinds import KNOWN_KINDS
from splent_io.splent_feature_events.models import Event
from splent_framework.admin import Panel
from splent_framework.content import public_or_preview
from splent_framework.decorators.decorators import has_role, role_required
from splent_framework.rich_text import is_safe_url
from splent_framework.roles import PANEL_ROLES
from splent_framework.services.service_locator import service_proxy
from splent_framework.settings.settings_schema import get_config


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
    public_or_preview(
        event,
        event is not None and event.published,
        endpoint="events.admin_index",
        view_args={"slug": slug},
        notice=_("This event is a draft and is not visible to the public."),
        roles=PANEL_ROLES,
    )
    return render_template(
        "events/detail.html",
        event=event,
        speaker_profile=events_service.speaker_profile(event),
    )


# =====================================================================
# ADMIN — domain-specific management (the "plugin" screen)
# =====================================================================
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


panel = Panel(
    events_bp,
    Event,
    order=("order", "starts_at", "title"),
    group="kind",
    groups=KNOWN_KINDS,
    check=_address_errors,
    # An event keeps the time on the venue's wall, as it was typed.
    moment=datetime.fromisoformat,
)
admin = events_bp.group("/admin/events", role_required(*PANEL_ROLES))


@admin.get("")
def admin_index():
    return panel.index(may_add=_may("events.admin_new"), may=_may)


@admin.route("/new", methods=["GET", "POST"])
def admin_new():
    return panel.new()


@admin.route("/<int:event_id>/edit", methods=["GET", "POST"])
def admin_edit(event_id):
    return panel.edit(event_id)


@admin.post("/<int:event_id>/move")
def admin_move(event_id):
    return panel.move(event_id)


@admin.post("/<int:event_id>/delete")
def admin_delete(event_id):
    return panel.delete(event_id)
