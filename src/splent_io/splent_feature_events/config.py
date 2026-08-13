"""
events feature configuration.

Injects environment variables into Flask app.config.
Add your feature's env vars here so the framework can track them.

To regenerate from source code: splent feature:inject-config splent_feature_events
"""

import os  # noqa: F401 — used when adding env vars below


def inject_config(app):
    # Main-nav label for this feature. Empty keeps the default "Events".
    app.config.setdefault(
        "EVENTS_NAV_LABEL", os.getenv("EVENTS_NAV_LABEL", "").strip()
    )
    app.config.update(
        {
            # Add your feature's env vars here, e.g.:
            # "MY_VAR": os.getenv("MY_VAR", "default_value"),
        }
    )
