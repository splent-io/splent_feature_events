from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import func

from splent_io.splent_feature_events.models import Event
from splent_framework.repositories.BaseRepository import BaseRepository


class EventsRepository(BaseRepository):
    def __init__(self):
        super().__init__(Event)

    def list_published(self) -> list[Event]:
        return (
            Event.query.filter_by(published=True)
            .order_by(Event.order.asc(), Event.starts_at.asc())
            .all()
        )

    def list_upcoming(self, today: date, limit: int | None = None) -> list[Event]:
        """Published events that have not finished yet, soonest first.

        An event is upcoming while the last day it occupies is today or later.
        Events without any date are not upcoming (nothing to count down to),
        so they never crowd the "next up" spots on the homepage.
        """
        start = datetime.combine(today, datetime.min.time())
        last_day = func.coalesce(Event.ends_at, Event.starts_at)
        query = (
            Event.query.filter(Event.published.is_(True))
            .filter(Event.starts_at.isnot(None))
            .filter(last_day >= start)
            .order_by(Event.starts_at.asc(), Event.order.asc())
        )
        if limit:
            query = query.limit(limit)
        return query.all()

    def get_by_slug(self, slug: str) -> Event | None:
        return Event.query.filter_by(slug=slug).first()
