"""A stored description is shown as rich text, never run.

The description of an event is HTML written in the panel or by a seeder, so
the event page renders it with the framework's rich_text filter. A script, an
event handler or a javascript: link stored in it does not reach the page,
and the formatting an editor writes does. Events has no admin preview, so
the public page is the one place the description is drawn as markup.
"""

import re

import pytest

from splent_framework.db import db
from splent_io.splent_feature_events.models import Event

DESCRIPTION = (
    "<p><strong>Bold</strong> and <em>italic</em> words.</p>"
    "<script>window.stored_marker = 1</script>"
    '<img src="/static/talk.png" alt="The room" onerror="window.stored_marker = 2">'
    '<a href="javascript:window.stored_marker = 3">a trap</a> and '
    '<a href="https://example.org/more">more</a>'
)


def _prose(html):
    """What the page draws inside the description's container."""
    match = re.search(r'<div class="prose">(.*?)</div>', html, re.DOTALL)
    assert match, "the page draws no description"
    return match.group(1)


def test_the_event_page_shows_the_description_without_its_scripts(test_client):
    with test_client.application.app_context():
        db.session.add(
            Event(title="A stored talk", slug="a-stored-talk", description=DESCRIPTION)
        )
        db.session.commit()
    response = test_client.get("/events/a-stored-talk")
    if response.status_code == 302:
        pytest.skip("the product under test keeps /events behind a login")
    assert response.status_code == 200
    prose = _prose(response.get_data(as_text=True))
    # What could run is gone, the script's text included.
    assert "<script" not in prose
    assert "onerror" not in prose
    assert "javascript:" not in prose
    assert "stored_marker" not in prose
    # The formatting stays, and so do the image, the safe link and the words
    # of the link that lost its address.
    assert "<strong>Bold</strong>" in prose
    assert "<em>italic</em>" in prose
    assert 'src="/static/talk.png"' in prose
    assert 'alt="The room"' in prose
    assert 'href="https://example.org/more"' in prose
    assert 'rel="noopener noreferrer"' in prose
    assert "a trap" in prose
