"""Integration tests for the EventsSeeder.

The seeder is the record of the InnoSoft Days XIII programme (3-6 November
2025) migrated from the old WordPress site, so these tests pin down its
shape rather than sample data.
"""

import os
from datetime import datetime

import pytest

from splent_framework.db import db

from splent_io.splent_feature_events import seeders
from splent_io.splent_feature_events.models import Event
from splent_io.splent_feature_events.seeders import EVENTS, EventsSeeder


@pytest.fixture
def seeded(test_client):
    with test_client.application.app_context():
        EventsSeeder().run()
        yield


def test_the_seeder_data_holds_the_whole_programme():
    assert len(EVENTS) == 23
    counts = {}
    for e in EVENTS:
        counts[e["kind"]] = counts.get(e["kind"], 0) + 1
    assert counts == {
        "talk": 8,
        "workshop": 3,
        "competition": 10,
        "ceremony": 2,
    }


def test_the_programme_data_is_chronological():
    starts = [e["starts_at"] for e in EVENTS]
    assert starts == sorted(starts)
    assert starts[0].date() == datetime(2025, 11, 3, 0, 0).date()
    assert starts[-1].date() == datetime(2025, 11, 6, 0, 0).date()


def test_every_poster_is_bundled():
    seed_dir = os.path.join(os.path.dirname(seeders.__file__), "seed_media")
    posters = [e["poster"] for e in EVENTS if e.get("poster")]
    assert len(posters) == 13
    for poster in posters:
        assert os.path.isfile(os.path.join(seed_dir, poster)), poster


def test_seeding_creates_every_activity(seeded):
    assert db.session.query(Event).count() == len(EVENTS)
    assert all(e.published for e in Event.query.all())


def test_events_keep_the_chronological_display_order(seeded):
    events = Event.query.order_by(Event.order.asc()).all()
    assert [e.title for e in events] == [e["title"] for e in EVENTS]
    assert [e.order for e in events] == list(range(1, len(EVENTS) + 1))


def test_the_zeller_keynote_carries_its_card_data(seeded):
    zeller = Event.query.filter_by(
        slug="andreas-zeller-new-ways-to-test-software-using-ai"
    ).one()
    assert zeller.kind == "talk"
    assert zeller.room == "Salón de Grados"
    assert zeller.starts_at == datetime(2025, 11, 6, 10, 30)
    assert zeller.ends_at == datetime(2025, 11, 6, 11, 30)
    assert "Andreas Zeller" in zeller.speaker
    assert zeller.link == "https://andreas-zeller.info/"
    assert "CISPA" in zeller.description
    if seeders.MediaService is not None:
        assert zeller.image
    else:
        assert zeller.image == ""


def test_documented_site_conflicts_use_the_editorial_fixes(seeded):
    caixabank = Event.query.filter_by(
        slug="caixabank-tech-qa-in-the-financial-world"
    ).one()
    assert caixabank.starts_at == datetime(2025, 11, 6, 11, 30)
    assert caixabank.ends_at == datetime(2025, 11, 6, 12, 30)

    escape = Event.query.filter_by(slug="escape-room-grace-s-enigma").one()
    assert escape.room == "A2.12"
    assert "A2.15" in escape.description

    tft = Event.query.filter_by(slug="esports-tft").one()
    assert tft.ends_at == datetime(2025, 11, 3, 20, 30)

    carranza = Event.query.filter_by(
        slug="manuel-carranza-artificial-vision-and-autonomous-driving"
    ).one()
    assert carranza.starts_at == datetime(2025, 11, 4, 8, 30)
    assert carranza.ends_at is None


def test_repeated_activities_are_one_row_with_the_first_slot(seeded):
    game_jam = Event.query.filter_by(slug="game-jam").one()
    assert game_jam.starts_at == datetime(2025, 11, 4, 15, 30)
    assert "6 November" in game_jam.description

    roguelikes = Event.query.filter_by(slug="tournament-roguelikes").one()
    assert roguelikes.starts_at == datetime(2025, 11, 4, 9, 30)
    assert "A4.33" in roguelikes.description
