"""An event's image and link stay addresses that are safe in a page.

The event page puts the image in the src of an img and the link in the href
of its "More info" button, so a javascript: address stored in either would
run in the browser of whoever opens the page or clicks the button. The admin
form refuses such an address, with the reason above the form and what was
typed still in it, and changes nothing. An address stored before the form
checked it renders through safe_url, as an empty href or src. An https
address is saved and shown as written.
"""

import re
from datetime import datetime, timedelta

import pytest
from flask_babel import force_locale, gettext
from markupsafe import escape

from splent_framework.db import db
from splent_io.splent_feature_auth.repositories import UserRepository
from splent_io.splent_feature_events.models import Event

TRAP = "javascript:alert(document.cookie)"

LINK_REFUSED = (
    "The link address must start with http://, https:// or mailto:, or be a "
    "path on this site."
)
IMAGE_REFUSED = (
    "The image address must start with http:// or https://, or be a path on this site."
)


def _sign_in_admin(test_client):
    with test_client.application.app_context():
        admin_id = (
            UserRepository()
            .create(
                email="addresses-admin-events@example.com",
                password="analytical",
                active=True,
                role="admin",
            )
            .id
        )
    with test_client.session_transaction() as session:
        session["_user_id"] = str(admin_id)
        session["_fresh"] = True


def _event(test_client, **columns):
    with test_client.application.app_context():
        event = Event(
            title=columns.pop("title", "A stored talk"),
            slug=columns.pop("slug", "a-stored-talk"),
            **columns,
        )
        db.session.add(event)
        db.session.commit()
        return event.id


def _stored(test_client, event_id):
    with test_client.application.app_context():
        event = db.session.get(Event, event_id)
        return {"title": event.title, "link": event.link, "image": event.image}


def _message(test_client, text):
    """*text* in the language the product answers in, as the page escapes it."""
    with test_client.application.test_request_context():
        return str(escape(gettext(text)))


def _speaks_spanish(app):
    supported = app.config.get("BABEL_SUPPORTED_LOCALES", [])
    if isinstance(supported, str):
        supported = supported.split(",")
    return "es" in [code.strip() for code in supported]


def _public_page(test_client, slug):
    response = test_client.get(f"/events/{slug}")
    if response.status_code == 302:
        pytest.skip("the product under test keeps /events behind a login")
    assert response.status_code == 200
    return response.get_data(as_text=True)


def _more_info_href(page):
    match = re.search(
        r'class="event-detail__actions"><a class="btn btn-primary" href="([^"]*)"',
        page,
    )
    assert match, "the page draws no More info button"
    return match.group(1)


def _image_src(page):
    match = re.search(r'<img class="event-detail__image" src="([^"]*)"', page)
    assert match, "the page draws no image"
    return match.group(1)


# =====================================================================
# The form refuses a javascript: address
# =====================================================================
@pytest.mark.parametrize(
    "field, message", [("link", LINK_REFUSED), ("image", IMAGE_REFUSED)]
)
def test_a_new_event_with_a_javascript_address_is_refused(test_client, field, message):
    _sign_in_admin(test_client)

    response = test_client.post(
        "/admin/events/new",
        data={"title": "A talk with a trap", "summary": "Typed by hand", field: TRAP},
    )

    assert response.status_code == 400
    page = response.get_data(as_text=True)
    assert _message(test_client, message) in page
    # The form is drawn again with what was typed.
    assert 'value="A talk with a trap"' in page
    assert ">Typed by hand</textarea>" in page
    assert f'value="{TRAP}"' in page
    with test_client.application.app_context():
        assert Event.query.count() == 0


@pytest.mark.parametrize(
    "field, message", [("link", LINK_REFUSED), ("image", IMAGE_REFUSED)]
)
def test_an_edit_with_a_javascript_address_changes_nothing(test_client, field, message):
    event_id = _event(
        test_client, link="https://keep.example/talk", image="/static/keep.png"
    )
    before = _stored(test_client, event_id)
    _sign_in_admin(test_client)

    response = test_client.post(
        f"/admin/events/{event_id}/edit",
        data={"title": "Renamed by hand", field: TRAP},
    )

    assert response.status_code == 400
    page = response.get_data(as_text=True)
    assert _message(test_client, message) in page
    assert 'value="Renamed by hand"' in page
    assert f'value="{TRAP}"' in page
    assert _stored(test_client, event_id) == before


@pytest.mark.parametrize(
    "address", ["JavaScript:alert(1)", " java\tscript:alert(1)", "data:text/html,x"]
)
def test_a_link_a_browser_would_run_is_refused_however_it_is_written(
    test_client, address
):
    _sign_in_admin(test_client)
    response = test_client.post(
        "/admin/events/new", data={"title": "Another trap", "link": address}
    )
    assert response.status_code == 400
    with test_client.application.app_context():
        assert Event.query.count() == 0


def test_the_refusal_is_in_spanish_for_a_spanish_reader(test_client):
    if not _speaks_spanish(test_client.application):
        pytest.skip("the product under test does not offer Spanish")
    _sign_in_admin(test_client)
    with test_client.session_transaction() as session:
        session["locale"] = "es"

    response = test_client.post(
        "/admin/events/new", data={"title": "Una trampa", "link": TRAP}
    )

    assert response.status_code == 400
    # The words are the catalogue's of the product, where another feature may
    # have the same text.
    with test_client.application.test_request_context(), force_locale("es"):
        refused = gettext(LINK_REFUSED)
    assert refused != LINK_REFUSED
    assert str(escape(refused)) in response.get_data(as_text=True)


# =====================================================================
# Safe addresses are saved as written
# =====================================================================
def test_a_new_event_with_https_addresses_is_saved(test_client):
    _sign_in_admin(test_client)

    response = test_client.post(
        "/admin/events/new",
        data={
            "title": "A safe talk",
            "link": "https://example.org/talk",
            "image": "/static/uploads/talk.png",
        },
    )

    assert response.status_code == 302
    with test_client.application.app_context():
        event = Event.query.filter_by(title="A safe talk").one()
        assert event.link == "https://example.org/talk"
        assert event.image == "/static/uploads/talk.png"


def test_an_edit_with_an_https_link_is_saved(test_client):
    event_id = _event(test_client, link="https://old.example")
    _sign_in_admin(test_client)

    response = test_client.post(
        f"/admin/events/{event_id}/edit",
        data={"title": "A stored talk", "link": "https://new.example/more"},
    )

    assert response.status_code == 302
    assert _stored(test_client, event_id)["link"] == "https://new.example/more"


# =====================================================================
# A stored address renders through safe_url
# =====================================================================
def test_a_stored_javascript_address_renders_empty(test_client):
    _event(test_client, link=TRAP, image="javascript:alert(2)", published=True)

    page = _public_page(test_client, "a-stored-talk")

    assert _more_info_href(page) == ""
    assert _image_src(page) == ""
    assert "javascript:alert" not in page


def test_a_stored_https_address_renders_as_written(test_client):
    _event(
        test_client,
        link="https://example.org/more",
        image="https://cdn.example.org/talk.png",
        published=True,
    )

    page = _public_page(test_client, "a-stored-talk")

    assert _more_info_href(page) == "https://example.org/more"
    assert _image_src(page) == "https://cdn.example.org/talk.png"


def test_the_admin_list_draws_a_stored_javascript_image_empty(test_client):
    event_id = _event(test_client, image="javascript:alert(2)")
    _sign_in_admin(test_client)

    page = test_client.get("/admin/events").get_data(as_text=True)

    assert f"/admin/events/{event_id}/edit" in page
    assert '<img src="" alt=""' in page
    assert "javascript:alert" not in page


def test_the_home_section_draws_a_stored_javascript_image_empty(test_client):
    from flask import request

    from splent_io.splent_feature_events.hooks import events_home_section

    _event(
        test_client,
        image="javascript:alert(2)",
        published=True,
        starts_at=datetime.now() + timedelta(days=30),
    )
    with test_client.application.test_request_context("/"):
        if request.endpoint != "public.index":
            pytest.skip("the product under test has no public home page")
        section = str(events_home_section())

    assert "A stored talk" in section
    assert '<img class="card__img" src="" alt="">' in section
    assert "javascript:alert" not in section
