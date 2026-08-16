import re
from datetime import date, datetime

from splent_io.splent_feature_events.repositories import EventsRepository
from splent_framework.services.BaseService import BaseService
from splent_framework.services.service_locator import service_proxy


class EventsService(BaseService):
    def __init__(self):
        super().__init__(EventsRepository())

    # ── Calendar helpers ────────────────────────────────────────────────
    @staticmethod
    def today() -> date:
        """The site's calendar day. Stored datetimes are naive Europe/Madrid,
        so today is anchored there; without tz data the container clock is
        close enough."""
        try:
            from zoneinfo import ZoneInfo

            return datetime.now(ZoneInfo("Europe/Madrid")).date()
        except Exception:
            return date.today()

    @staticmethod
    def is_past(event, today: date | None = None) -> bool:
        """An event is past when the last day it occupies is before today.
        Events without a date never age out."""
        today = today or EventsService.today()
        last = event.ends_at or event.starts_at
        return last is not None and last.date() < today

    # ── Queries ─────────────────────────────────────────────────────────
    def list_published(self):
        return self.repository.list_published()

    def list_upcoming(self, limit: int | None = 3):
        """The next published events, soonest first (see repository)."""
        return self.repository.list_upcoming(self.today(), limit=limit)

    def get_by_slug(self, slug: str):
        return self.repository.get_by_slug(slug)

    # ── Soft link to the team directory ─────────────────────────────────
    def speaker_profile(self, event):
        """The team member behind ``event.speaker``, when the product also
        installs the team feature and a published member carries that exact
        name. Optional by design: events never requires team, so this returns
        None (and the speaker stays plain text) whenever the lookup cannot be
        answered."""
        name = (getattr(event, "speaker", "") or "").strip()
        # The speaker field often carries the affiliation, "Name (Company)";
        # the directory knows people by name alone.
        name = re.sub(r"\s*\([^)]*\)\s*$", "", name).strip()
        if not name:
            return None
        try:
            return service_proxy("TeamService").find_by_name(name)
        except Exception:
            return None
