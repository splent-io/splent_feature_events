"""
events feature configuration.

Injects environment variables into Flask app.config.
Add your feature's env vars here so the framework can track them.

To regenerate from source code: splent feature:inject-config splent_feature_events
"""

import os  # noqa: F401 — used when adding env vars below


def inject_config(app):
    # Main-nav label for this feature. Empty keeps the default "Events".
    app.config.setdefault("EVENTS_NAV_LABEL", os.getenv("EVENTS_NAV_LABEL", "").strip())
    app.config.update(
        {
            # Keep past events on the public list. An unset or empty value
            # keeps them, so a blank line in a .env cannot silently trim a
            # public page. Also admin-editable in the settings panel, which
            # wins at request time.
            "EVENTS_SHOW_PAST": os.getenv("EVENTS_SHOW_PAST", "").strip().lower()
            not in ("0", "false", "no"),
            # How many upcoming events the homepage section shows; 0 hides
            # it. Also admin-editable in the settings panel, which wins.
            "EVENTS_HOME_COUNT": _int_env("EVENTS_HOME_COUNT", 3),
        }
    )


def _int_env(name, default):
    raw = os.getenv(name, "").strip()
    try:
        return int(raw) if raw else default
    except ValueError:
        return default
