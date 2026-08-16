"""The kinds of activity an event can be.

``Event.kind`` is free text so a product can invent its own ("stand",
"esports"), but the ones every conference has are declared here with a
translatable label. Templates render ``_(event.kind)``: a declared kind
shows its translation, an invented one shows as typed. Listing them here
is also what makes the strings reach the message catalogue.
"""

from flask_babel import lazy_gettext as _l

KNOWN_KINDS = ["talk", "workshop", "competition", "ceremony"]

# Kinds recovered from past editions and worth a proper label.
EXTRA_KINDS = ["social", "stand", "mentoring", "activity"]

KIND_LABELS = {
    "talk": _l("talk"),
    "workshop": _l("workshop"),
    "competition": _l("competition"),
    "ceremony": _l("ceremony"),
    "social": _l("social"),
    "stand": _l("stand"),
    "mentoring": _l("mentoring"),
    "activity": _l("activity"),
}
