"""Each row of the events list offers the buttons its screens open for that
event.

The list asks has_role, with the endpoint a button opens and the event of
its row in view_args, before it draws Move, Edit and delete, and asks the
same about adding an event before it draws "+ Add event". An access policy
another feature registers for the events admin then decides each button as
it decides the screen. The view is dispatched without the before_request
hooks other features install, so these tests check this feature's list in
any product.
"""

from html.parser import HTMLParser

import pytest
from flask_login import login_user

from splent_framework.db import db
from splent_framework.decorators.decorators import register_access_policy
from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_auth.repositories import UserRepository
from splent_io.splent_feature_events.models import Event

pytestmark = pytest.mark.usefixtures("no_access_policies")


class _Buttons(HTMLParser):
    """Where the page's links and forms lead."""

    def __init__(self):
        super().__init__()
        self.links = set()
        self.forms = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            self.links.add(attrs["href"])
        elif tag == "form" and attrs.get("action"):
            self.forms.add(attrs["action"])


def _setup(app):
    """Two events and a plain account."""
    with app.app_context():
        ids = {}
        for key in ("mine", "theirs"):
            event = Event(title=f"Row {key}", slug=f"row-{key}")
            db.session.add(event)
            db.session.commit()
            ids[key] = event.id
        ids["user"] = (
            UserRepository()
            .create(
                email="rows-events@example.com",
                password="analytical",
                active=True,
                role="user",
            )
            .id
        )
        return ids


def _list(app, user_id):
    """The buttons the list draws for the account, the view's own way."""
    with app.test_request_context("/admin/events"):
        login_user(db.session.get(User, user_id))
        response = app.make_response(app.dispatch_request())
    assert response.status_code == 200
    buttons = _Buttons()
    buttons.feed(response.get_data(as_text=True))
    return buttons


def _row(event_id):
    return (
        {f"/admin/events/{event_id}/edit"},
        {f"/admin/events/{event_id}/move", f"/admin/events/{event_id}/delete"},
    )


def test_each_row_offers_what_the_policy_allows_for_its_event(test_client):
    app = test_client.application
    ids = _setup(app)
    asked = []

    def one_event(user, endpoint, view_args):
        asked.append((endpoint, view_args.get("event_id")))
        if endpoint == "events.admin_index":
            return True
        return view_args.get("event_id") == ids["mine"]

    register_access_policy("events.admin", one_event)
    buttons = _list(app, ids["user"])

    links, forms = _row(ids["mine"])
    assert links <= buttons.links
    assert forms <= buttons.forms
    links, forms = _row(ids["theirs"])
    assert not links & buttons.links
    assert not forms & buttons.forms
    for endpoint in ("events.admin_edit", "events.admin_move", "events.admin_delete"):
        assert (endpoint, ids["theirs"]) in asked


def test_the_add_button_follows_the_policy(test_client):
    app = test_client.application
    ids = _setup(app)

    def no_new_events(user, endpoint, view_args):
        return endpoint != "events.admin_new"

    register_access_policy("events.admin", no_new_events)
    assert "/admin/events/new" not in _list(app, ids["user"]).links


@pytest.mark.parametrize("role", ["staff", "admin"])
def test_the_panel_roles_get_every_button(test_client, role):
    app = test_client.application
    ids = _setup(app)
    with app.app_context():
        user = db.session.get(User, ids["user"])
        user.role = role
        db.session.commit()
    buttons = _list(app, ids["user"])
    assert "/admin/events/new" in buttons.links
    for key in ("mine", "theirs"):
        links, forms = _row(ids[key])
        assert links <= buttons.links
        assert forms <= buttons.forms
