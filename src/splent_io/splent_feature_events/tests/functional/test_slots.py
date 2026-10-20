"""
Functional tests for the template slots events opens to other features.

A feature that builds on events (editions, for example) adds to these pages
through hooks instead of copying the templates. Fallback slots
(``events.list.title``, ``events.list.hero``, ``events.list.content``) keep the
built-in markup while nobody contributes, and replace it when someone does.
Per-item slots (``events.detail.before_meta``, ``events.admin.list.event_meta``,
``events.admin.form.fields``) hand the event to each callback. The header slot
``events.admin.list.actions`` adds buttons beside "+ Add event".
"""

from contextlib import contextmanager

import pytest

from markupsafe import Markup

from splent_framework.db import db
from splent_framework.hooks.template_hooks import (
    get_template_hooks,
    register_template_hook,
    remove_template_hook,
)
from splent_io.splent_feature_events.models import Event

# The page's own hero (render_block("hero")). Markup, not copy, so the
# assertions hold in whatever language the product serves.
_BASE_HERO = 'class="block block-hero"'


@contextmanager
def _hook(name, func):
    """Register a callback for the length of one test only."""
    register_template_hook(name, func)
    try:
        yield
    finally:
        remove_template_hook(name, func)


def _seed(app):
    with app.app_context():
        event = Event(title="Slot talk", slug="slot-talk", room="A1")
        db.session.add(event)
        db.session.commit()
        return event.id


def _public(test_client, path):
    response = test_client.get(path)
    if response.status_code != 200:
        pytest.skip("the product under test keeps public pages behind a login")
    return response.data.decode()


@pytest.fixture
def admin_client(test_client):
    """The test client signed in as an admin, a role the events admin lets in."""
    auth = pytest.importorskip("splent_io.splent_feature_auth.models")
    app = test_client.application
    with app.app_context():
        user = auth.User(email="events-slots@example.com", active=True, role="admin")
        user.set_password("secret")
        db.session.add(user)
        db.session.commit()
    test_client.post(
        "/login",
        data={"email": "events-slots@example.com", "password": "secret"},
        follow_redirects=True,
    )
    response = test_client.get("/admin/events")
    if response.status_code != 200:
        pytest.skip("the product under test does not sign in through /login")
    return test_client


# ── Public list: fallback slots ──────────────────────────────────────────


def test_list_without_contributions_keeps_the_built_in_page(test_client):
    _seed(test_client.application)
    html = _public(test_client, "/events")
    assert _BASE_HERO in html
    assert 'class="card-grid"' in html
    assert "Slot talk" in html


def test_list_title_slot_replaces_the_heading_and_keeps_the_site_name(
    test_client,
):
    with _hook("events.list.title", lambda: "Contributed title"):
        html = _public(test_client, "/events")
    title = html.split("<title>", 1)[1].split("</title>", 1)[0]
    assert title.strip().startswith("Contributed title")
    # The shell writes the site name after the page's, whatever separator the theme uses.
    assert title.strip() != "Contributed title"


def test_list_hero_slot_replaces_the_hero(test_client):
    def hero():
        return Markup('<section class="contributed-hero">Hero</section>')

    with _hook("events.list.hero", hero):
        html = _public(test_client, "/events")
    assert 'class="contributed-hero"' in html
    assert _BASE_HERO not in html


def test_list_content_slot_replaces_the_card_grid(test_client):
    _seed(test_client.application)

    def content():
        return Markup('<div class="contributed-content">Programme</div>')

    with _hook("events.list.content", content):
        html = _public(test_client, "/events")
    assert 'class="contributed-content"' in html
    assert 'class="card-grid"' not in html


def test_a_callback_that_declines_keeps_the_fallback(test_client):
    with _hook("events.list.hero", lambda: ""):
        html = _public(test_client, "/events")
    assert _BASE_HERO in html


# ── Public detail: per-event slot ────────────────────────────────────────


def test_detail_before_meta_slot_receives_the_event(test_client):
    _seed(test_client.application)

    def before_meta(event):
        return Markup(f'<p class="contributed-meta">{event.slug}</p>')

    with _hook("events.detail.before_meta", before_meta):
        html = _public(test_client, "/events/slot-talk")
    marker = '<p class="contributed-meta">slot-talk</p>'
    assert marker in html
    assert html.index(marker) < html.index('class="event-meta"')


# ── Admin list: header actions and per-row meta ──────────────────────────


def test_admin_list_without_contributions_has_only_the_add_button(admin_client):
    if get_template_hooks("events.admin.list.actions"):
        pytest.skip("a feature of this product adds header buttons")
    _seed(admin_client.application)
    html = admin_client.get("/admin/events").data.decode()
    assert "+ Add event" in html
    assert 'class="d-flex gap-2"' not in html


def test_admin_list_actions_slot_adds_buttons_beside_add(admin_client):
    def actions():
        return Markup('<a class="btn contributed-action" href="#">More</a>')

    with _hook("events.admin.list.actions", actions):
        html = admin_client.get("/admin/events").data.decode()
    assert 'class="d-flex gap-2"' in html
    assert html.index("+ Add event") < html.index("contributed-action")


def test_admin_list_event_meta_slot_receives_each_event(admin_client):
    _seed(admin_client.application)

    def meta(event):
        return Markup(f' · <span class="contributed-row">{event.slug}</span>')

    with _hook("events.admin.list.event_meta", meta):
        html = admin_client.get("/admin/events").data.decode()
    assert '<span class="contributed-row">slot-talk</span>' in html


# ── Admin form: extra fields ─────────────────────────────────────────────


def test_admin_form_fields_slot_gets_none_on_create(admin_client):
    seen = []

    def fields(event):
        seen.append(event)
        return Markup('<div class="contributed-field"></div>')

    with _hook("events.admin.form.fields", fields):
        html = admin_client.get("/admin/events/new").data.decode()
    assert seen == [None]
    assert html.index("known-groups") < html.index("contributed-field")
    assert html.index("contributed-field") < html.index('name="speaker"')


def test_admin_form_fields_slot_gets_the_event_on_edit(admin_client):
    event_id = _seed(admin_client.application)

    def fields(event):
        return Markup(f'<div class="contributed-field">{event.slug}</div>')

    with _hook("events.admin.form.fields", fields):
        html = admin_client.get(f"/admin/events/{event_id}/edit").data.decode()
    assert '<div class="contributed-field">slot-talk</div>' in html
