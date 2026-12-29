"""A save the form refuses keeps what was typed, and the notices are in the
reader's language (splent_framework.admin.Panel)."""

import pytest

from splent_framework.db import db
from splent_io.splent_feature_auth.repositories import UserRepository
from splent_io.splent_feature_events.models import Event


@pytest.fixture
def admin(test_client, no_access_policies):
    with test_client.application.app_context():
        user_id = (
            UserRepository()
            .create(
                email="screens-events@example.com",
                password="analytical",
                active=True,
                role="admin",
            )
            .id
        )
    with test_client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True
    return test_client


def _notices(client):
    with client.session_transaction() as session:
        return [text for _kind, text in session.pop("_flashes", [])]


def test_adding_editing_and_removing(admin):
    form = {"title": "First", "summary": "Written", "order": "2"}
    assert admin.post("/admin/events/new", data=form).status_code == 302
    (added,) = _notices(admin)
    assert "First" in added
    with admin.application.app_context():
        item = Event.query.one()
        item_id = item.id
        assert (item.title, item.summary, item.order) == ("First", "Written", 2)
    path = f"/admin/events/{item_id}"
    assert "Written" in admin.get(path + "/edit").get_data(as_text=True)
    admin.post(path + "/edit", data={**form, "title": "Second"})
    with admin.application.app_context():
        assert db.session.get(Event, item_id).title == "Second"
    admin.post(path + "/delete")
    with admin.application.app_context():
        assert Event.query.count() == 0
    updated, removed = _notices(admin)
    assert "Second" in updated and "Second" in removed


@pytest.mark.parametrize("screen", ["new", "edit"])
def test_a_refused_save_keeps_what_was_typed(admin, screen):
    with admin.application.app_context():
        item = Event(title="Stored", slug="stored")
        db.session.add(item)
        db.session.commit()
        path = f"{item.id}/edit" if screen == "edit" else "new"

    response = admin.post(
        f"/admin/events/{path}", data={"title": "", "summary": "Typed at length"}
    )

    assert response.status_code == 400
    assert "Typed at length" in response.get_data(as_text=True)
    with admin.application.app_context():
        assert Event.query.one().title == "Stored"


def test_an_event_keeps_the_time_as_it_was_typed(admin):
    times = {"starts_at": "2027-05-10T09:30", "ends_at": "2027-05-10T10:30"}
    admin.post("/admin/events/new", data={"title": "Opening", **times})
    with admin.application.app_context():
        event = Event.query.one()
        assert event.starts_at.isoformat(timespec="minutes") == times["starts_at"]
        path = f"/admin/events/{event.id}/edit"
    page = admin.get(path).get_data(as_text=True)
    assert all(f'value="{time}"' in page for time in times.values())
