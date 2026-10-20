"""Only the panel's accounts manage the events.

The admin screens only asked for a login, so any registered account could
create, change and delete events, and the sidebar offered the link to
everyone. Staff and admins get in, a plain account gets 403 and an anonymous
visitor is sent to log in.

Another feature may narrow these screens further before the view runs, in a
before_request hook, or decide for them through an access policy
(edition_staff does both, per edition, and keeps out a staff account without
a role in some edition). The tests over HTTP see the product as a visitor
does. The tests of the screen's own gate and of the sidebar link dispatch the
view without those hooks and with no other feature's policy registered, so
they check this feature's decorator in any product.
"""

import re

import pytest
from flask_login import login_user
from werkzeug.exceptions import Forbidden

from splent_framework.db import db
from splent_framework.decorators import decorators
from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_auth.repositories import UserRepository
from splent_io.splent_feature_events.models import Event

# Every admin route of the feature and what a panel account gets back. The
# id in a rule is replaced with a real event. test_every_admin_route_is_listed
# keeps the list complete, so a new route cannot skip these checks.
ADMIN_ENDPOINTS = [
    ("GET", "/admin/events", 200),
    ("GET", "/admin/events/new", 200),
    ("POST", "/admin/events/new", 302),
    ("GET", "/admin/events/<int:event_id>/edit", 200),
    ("POST", "/admin/events/<int:event_id>/edit", 302),
    ("POST", "/admin/events/<int:event_id>/move", 302),
    ("POST", "/admin/events/<int:event_id>/delete", 302),
]

FORM = {"title": "Written in the panel", "kind": "talk", "group": "workshop"}

ORIGINAL_TITLE = "An event of the panel"


def _ids(endpoint):
    method, rule, _ = endpoint
    return f"{method} {rule}"


def _account(test_client, email, role):
    with test_client.application.app_context():
        user = UserRepository().create(
            email=email, password="analytical", active=True, role=role
        )
        return user.id


def _sign_in(test_client, role):
    user_id = _account(test_client, f"{role}-events@example.com", role)
    with test_client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True


def _url(test_client, rule):
    with test_client.application.app_context():
        event = Event(title=ORIGINAL_TITLE, slug="an-event-of-the-panel")
        db.session.add(event)
        db.session.commit()
        return re.sub(r"<[^>]+>", str(event.id), rule)


def _call(test_client, method, rule):
    url = _url(test_client, rule)
    if method == "POST":
        return test_client.post(url, data=FORM)
    return test_client.get(url)


@pytest.fixture
def own_rules_only(monkeypatch):
    """No access policy another feature registered is asked, only this
    feature's roles. The registry belongs to the process, so a product that
    installs edition_staff has its policy in place for every test."""
    monkeypatch.setattr(decorators, "_policies", {})


def _own_gate(test_client, role, method, rule):
    """What the view answers when no other feature's hook runs before it."""
    app = test_client.application
    user_id = _account(test_client, f"gate-{role}-events@example.com", role)
    url = _url(test_client, rule)
    with app.test_request_context(url, method=method, data=FORM):
        login_user(db.session.get(User, user_id))
        try:
            return app.make_response(app.dispatch_request()).status_code
        except Forbidden:
            return 403


def _titles(test_client):
    with test_client.application.app_context():
        return [e.title for e in Event.query.all()]


@pytest.mark.parametrize("endpoint", ADMIN_ENDPOINTS, ids=_ids)
def test_anonymous_is_sent_to_log_in(test_client, endpoint):
    method, rule, _ = endpoint
    response = _call(test_client, method, rule)
    assert response.status_code == 302
    assert "login" in response.headers["Location"]


@pytest.mark.parametrize("endpoint", ADMIN_ENDPOINTS, ids=_ids)
def test_a_plain_account_is_refused(test_client, endpoint):
    method, rule, _ = endpoint
    _sign_in(test_client, "user")
    assert _call(test_client, method, rule).status_code == 403
    # Nothing was written, edited or removed on the way to the 403.
    assert _titles(test_client) == [ORIGINAL_TITLE]


@pytest.mark.parametrize("endpoint", ADMIN_ENDPOINTS, ids=_ids)
def test_an_admin_gets_in(test_client, endpoint):
    method, rule, expected = endpoint
    _sign_in(test_client, "admin")
    response = _call(test_client, method, rule)
    assert response.status_code == expected
    if expected == 302:
        assert "login" not in response.headers["Location"]


@pytest.mark.usefixtures("own_rules_only")
@pytest.mark.parametrize("endpoint", ADMIN_ENDPOINTS, ids=_ids)
def test_the_screen_refuses_a_plain_account_itself(test_client, endpoint):
    method, rule, _ = endpoint
    assert _own_gate(test_client, "user", method, rule) == 403
    assert _titles(test_client) == [ORIGINAL_TITLE]


@pytest.mark.usefixtures("own_rules_only")
@pytest.mark.parametrize("role", ["staff", "admin"])
@pytest.mark.parametrize("endpoint", ADMIN_ENDPOINTS, ids=_ids)
def test_the_screen_lets_a_panel_account_in(test_client, endpoint, role):
    method, rule, expected = endpoint
    assert _own_gate(test_client, role, method, rule) == expected


def test_every_admin_route_is_listed(test_app):
    served = {
        (method, rule.rule)
        for rule in test_app.url_map.iter_rules()
        if rule.endpoint.startswith("events.") and rule.rule.startswith("/admin")
        for method in rule.methods - {"HEAD", "OPTIONS"}
    }
    assert served == {(method, rule) for method, rule, _ in ADMIN_ENDPOINTS}


@pytest.mark.usefixtures("own_rules_only")
@pytest.mark.parametrize(
    "role, shown", [("user", False), ("staff", True), ("admin", True)]
)
def test_the_sidebar_link_is_only_for_the_panel(test_client, role, shown):
    from splent_io.splent_feature_events.hooks import events_admin_link

    user_id = _account(test_client, f"sidebar-{role}-events@example.com", role)
    with test_client.application.test_request_context():
        login_user(db.session.get(User, user_id))
        assert ("/admin/events" in events_admin_link()) is shown
