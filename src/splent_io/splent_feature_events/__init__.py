from splent_framework.blueprints.base_blueprint import create_blueprint
from splent_framework.nav.nav_registry import register_nav_item
from splent_framework.services.service_locator import register_service

from splent_io.splent_feature_events.services import EventsService

events_bp = create_blueprint(__name__)


def init_feature(app):
    from splent_framework.assets.asset_registry import register_asset
    from splent_framework.settings.settings_schema import register_settings

    # Events are managed through their OWN custom admin screens (see routes.py
    # and hooks.py) — the WordPress-plugin pattern — instead of the generic
    # admin resource, so it does not call register_admin_resource.
    register_service(app, "EventsService", EventsService)
    label = app.config.get("EVENTS_NAV_LABEL", "") or "Events"
    register_nav_item(key="events", label=label, href="/events", order=10)
    # Admin-configurable behaviour (framework renders the panel from this
    # schema). EVENTS_NAV_LABEL stays env-only: the nav registers at init
    # time, so a panel value would claim a change it cannot deliver until
    # restart.
    register_settings(
        "events",
        "Events",
        [
            {
                "key": "show_past",
                "type": "bool",
                "default": "1",
                "label": "Show past events",
                "help": "Keep events whose day has passed on the public list. Off hides them once they are over.",
            },
            {
                "key": "home_count",
                "type": "int",
                "default": "3",
                "label": "Events on the homepage",
                "help": "How many upcoming events the homepage section shows. Zero hides the section.",
            },
        ],
        icon="calendar",
    )
    # Public event-detail stylesheet (token-driven; styled by the active skin).
    register_asset(
        "css", "events.assets", order=100, subfolder="css", filename="events.css"
    )


def inject_context_vars(app):
    return {}
