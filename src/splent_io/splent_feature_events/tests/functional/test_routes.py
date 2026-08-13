"""
Functional tests for splent_feature_events.

Functional tests use Flask's test client to exercise full HTTP
request/response cycles (GET, POST, redirects, rendered HTML).
"""

from datetime import datetime, timedelta

import pytest

from splent_framework.db import db
from splent_io.splent_feature_events.models import Event


def _seed_events(app):
    """One clearly past, one clearly future and one dateless event."""
    with app.app_context():
        db.session.add(
            Event(
                title="Past talk",
                slug="past-talk",
                starts_at=datetime.now() - timedelta(days=30),
                ends_at=datetime.now() - timedelta(days=30),
            )
        )
        db.session.add(
            Event(
                title="Future talk",
                slug="future-talk",
                starts_at=datetime.now() + timedelta(days=30),
            )
        )
        db.session.add(Event(title="Timeless talk", slug="timeless-talk"))
        db.session.commit()


def _public_list(test_client):
    response = test_client.get("/events")
    if response.status_code != 200:
        pytest.skip("the product under test keeps /events behind a login")
    return response.data.decode()


def test_index_is_reachable(test_client):
    """Verify the feature index route exists (200 if public, 302 if login required)."""
    response = test_client.get("/events")
    assert response.status_code in (200, 302)


def test_past_events_render_by_default(test_client):
    """Out of the box the list keeps the whole programme, past included."""
    _seed_events(test_client.application)
    html = _public_list(test_client)
    assert "Past talk" in html
    assert "Future talk" in html
    assert "Timeless talk" in html


def test_show_past_off_hides_finished_events(test_client):
    """With show_past off (read at request time) only past events disappear."""
    app = test_client.application
    _seed_events(app)
    original = app.config.get("EVENTS_SHOW_PAST", True)
    app.config["EVENTS_SHOW_PAST"] = False
    try:
        html = _public_list(test_client)
    finally:
        app.config["EVENTS_SHOW_PAST"] = original
    assert "Past talk" not in html
    assert "Future talk" in html
    assert "Timeless talk" in html
