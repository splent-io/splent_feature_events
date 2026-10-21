"""A draft event stays off the public site, and the panel previews it.

The list and the home page leave out an unpublished event, but its page
answered anyone who knew or guessed the slug. It now answers 404 to an
anonymous visitor and to a plain account. The accounts that open the
panel's event screens still open it, told that it is a draft, so they can
check it before publishing. The page asks with the panel's endpoint and the
slug, so an access policy another feature registers for those screens
decides the preview too, for each event.
"""

import pytest
from flask_babel import gettext

from splent_framework.db import db
from splent_framework.decorators.decorators import register_access_policy
from splent_io.splent_feature_auth.repositories import UserRepository
from splent_io.splent_feature_events.models import Event

DRAFT_NOTICE = "This event is a draft and is not visible to the public."


def _content(test_client):
    with test_client.application.app_context():
        db.session.add(Event(title="Unannounced", slug="unannounced", published=False))
        db.session.add(Event(title="Kept back", slug="kept-back", published=False))
        db.session.add(Event(title="Announced", slug="announced", published=True))
        db.session.commit()


def _account(test_client, email, role):
    with test_client.application.app_context():
        return (
            UserRepository()
            .create(email=email, password="analytical", active=True, role=role)
            .id
        )


def _sign_in_as(test_client, user_id):
    with test_client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True


def _notice(test_client):
    """The draft notice in the language the product answers in."""
    with test_client.application.test_request_context():
        return gettext(DRAFT_NOTICE)


def _public(test_client, path):
    response = test_client.get(path)
    if response.status_code == 302 and "login" in response.headers["Location"]:
        pytest.skip("the product under test keeps /events behind a login")
    return response


@pytest.mark.parametrize("role", [None, "user"])
def test_a_draft_answers_404_to_the_public(test_client, role):
    _content(test_client)
    if role:
        _sign_in_as(
            test_client, _account(test_client, "plain-events@example.com", role)
        )
    assert _public(test_client, "/events/announced").status_code == 200
    draft = _public(test_client, "/events/unannounced")
    assert draft.status_code == 404
    assert b"Unannounced" not in draft.data


def test_the_site_admin_previews_a_draft_with_a_notice(test_client):
    _content(test_client)
    _sign_in_as(test_client, _account(test_client, "admin-events@example.com", "admin"))
    notice = _notice(test_client)

    draft = _public(test_client, "/events/unannounced")

    assert draft.status_code == 200
    assert "Unannounced" in draft.get_data(as_text=True)
    assert notice in draft.get_data(as_text=True)
    # A published event carries no notice.
    published = _public(test_client, "/events/announced")
    assert notice not in published.get_data(as_text=True)


@pytest.mark.usefixtures("no_access_policies")
@pytest.mark.parametrize("role", ["staff", "admin"])
def test_the_panel_roles_preview_a_draft(test_client, role):
    """With no other feature's policy, the roles of the panel decide."""
    _content(test_client)
    _sign_in_as(test_client, _account(test_client, f"{role}-events@example.com", role))
    draft = _public(test_client, "/events/unannounced")
    assert draft.status_code == 200
    assert _notice(test_client) in draft.get_data(as_text=True)


def test_an_access_policy_decides_the_preview_of_each_draft_by_its_slug(
    test_client, no_access_policies
):
    """The page hands the policy the slug, so it can open one draft only."""
    _content(test_client)
    editor_id = _account(test_client, "one-draft-events@example.com", "user")
    asked = []

    def one_draft(user, endpoint, view_args):
        asked.append((endpoint, view_args.get("slug")))
        return user.id == editor_id and view_args.get("slug") == "unannounced"

    register_access_policy("events.admin", one_draft)
    _sign_in_as(test_client, editor_id)
    assert _public(test_client, "/events/unannounced").status_code == 200
    assert _public(test_client, "/events/kept-back").status_code == 404
    assert ("events.admin_index", "unannounced") in asked
    assert ("events.admin_index", "kept-back") in asked
