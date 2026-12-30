"""The delete button asks for confirmation with the event's title intact.

The question is translated, and the title goes into it escaped, in the
form's data-confirm, which the framework's script reads as text: a quote,
a double quote or a closing script tag in the title stays part of the text
the browser shows, and there is no inline script for it to break out of.
"""

from html.parser import HTMLParser

import pytest
from flask_babel import force_locale, gettext

from splent_framework.db import db
from splent_io.splent_feature_auth.repositories import UserRepository
from splent_io.splent_feature_events.models import Event

TITLE = """Ada's "first" talk </script><script>alert(1)</script>"""


class _Confirmations(HTMLParser):
    """The data-confirm question of each form, by where the form leads, as
    the browser reads it once the attribute is unescaped, and whether any
    form still carries an inline onsubmit."""

    def __init__(self):
        super().__init__()
        self.questions = {}
        self.inline = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form":
            self.inline = self.inline or bool(attrs.get("onsubmit"))
            if attrs.get("data-confirm"):
                self.questions[attrs.get("action")] = attrs["data-confirm"]


def _question(test_client, locale=None):
    """What the delete button of an event titled TITLE asks, in *locale*
    when given, read back from the form's data-confirm."""
    app = test_client.application
    with app.app_context():
        admin = UserRepository().create(
            email="confirm-admin-events@example.com",
            password="analytical",
            active=True,
            role="admin",
        )
        event = Event(title=TITLE, slug="a-quoted-talk")
        db.session.add(event)
        db.session.commit()
        admin_id, event_id = admin.id, event.id
    with test_client.session_transaction() as session:
        session["_user_id"] = str(admin_id)
        session["_fresh"] = True
        if locale:
            session["locale"] = locale
    response = test_client.get("/admin/events")
    assert response.status_code == 200
    page = _Confirmations()
    page.feed(response.get_data(as_text=True))
    assert not page.inline
    return page.questions[f"/admin/events/{event_id}/delete"]


def test_a_quote_in_the_title_does_not_break_the_confirmation(test_client):
    question = _question(test_client)
    with test_client.application.test_request_context():
        expected = gettext("Remove %(name)s?", name=TITLE)
    # One string literal, which holds the whole title and nothing else.
    assert question == expected
    assert TITLE in question


def test_the_question_is_in_spanish_for_a_spanish_reader(test_client):
    supported = test_client.application.config.get("BABEL_SUPPORTED_LOCALES", [])
    if isinstance(supported, str):
        supported = supported.split(",")
    if "es" not in [code.strip() for code in supported]:
        pytest.skip("the product under test does not offer Spanish")
    # The words are the catalogue's of the product, where another feature may
    # have the same text.
    with test_client.application.test_request_context(), force_locale("es"):
        expected = gettext("Remove %(name)s?", name=TITLE)
    assert _question(test_client, "es") == expected != f"Remove {TITLE}?"
