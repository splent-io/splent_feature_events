"""Template hooks for splent_feature_events.

* ``layout.authenticated_sidebar``: admin sidebar link to the events screen,
  for the accounts the screen lets in.
* ``home.section``: the next events on the homepage. The shell (public) knows
  nothing about events; this feature contributes its own section, and the
  section disappears with the feature, which is the SPL variability showing
  in the UI.
"""

from flask import render_template, request, url_for
from flask_babel import gettext as _
from markupsafe import Markup

from splent_framework.decorators.decorators import has_role
from splent_framework.hooks.template_hooks import register_template_hook
from splent_framework.services.service_locator import service_proxy
from splent_framework.settings.settings_schema import get_config
from splent_framework.roles import PANEL_ROLES


def events_admin_link():
    """Sidebar entry for the Events management screen (the WP-plugin pattern).

    Drawn for the accounts the screen lets in. Asking with the endpoint the
    link opens makes it follow an access policy another feature registers.
    """
    if not has_role(*PANEL_ROLES, endpoint="events.admin_index"):
        return ""
    active = (
        "active"
        if request.endpoint and request.endpoint.startswith("events.admin")
        else ""
    )
    return (
        f'<li class="sidebar-item {active}">'
        f'<a class="sidebar-link" href="{url_for("events.admin_index")}">'
        '<i class="align-middle" data-feather="calendar"></i> '
        f'<span class="align-middle">{_("Events")}</span>'
        "</a>"
        "</li>"
    )


def events_home_section():
    """The next few events, on the homepage only.

    Upcoming means not finished yet, so the section never announces last
    year's programme as what comes next. How many to show is admin-editable
    (settings panel, "Events on the homepage"); zero hides the section.
    Renders nothing when there is nothing upcoming, so the slot collapses.
    """
    if request.endpoint != "public.index":
        return ""
    try:
        limit = int(get_config("events").get("home_count", 3) or 0)
    except (TypeError, ValueError):
        limit = 3
    if limit <= 0:
        return ""
    try:
        events = service_proxy("EventsService").list_upcoming(limit=limit)
    except Exception:
        return ""
    if not events:
        return ""
    return Markup(render_template("events/hooks/home_section.html", events=events))


register_template_hook("layout.authenticated_sidebar", events_admin_link)
register_template_hook("home.section", events_home_section, order=20)
