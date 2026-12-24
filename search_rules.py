"""Whole-phrase filters for personal search. All dates come from the server."""
from dataclasses import dataclass
from datetime import date, timedelta

import search_intents

# Only the three deadline sources carry personal due dates. Trip dates,
# booking dates, meal deliveries and supply need-by dates are different.
_SOURCES = {
    "approvals": ("approvals",),
    "all": ("for_me", "shared_work", "travel"),
    "tasks": ("shared_work",),
    "documents": ("for_me",),
    "claims": ("travel",),
}
_PERIODS = ("today", "tomorrow", "this week", "next week")
_PHRASES = {
    phrase: ("approvals", "") for phrase in (
        "my pending approvals", "pending approvals", "waiting for my approval",
        "what needs my approval", "what do i need to approve", "what are my pending approvals",
        "pending approvals ko", "mga kailangan kong aprubahan", "ano ang kailangan kong aprubahan",
    )
}
for period in _PERIODS:
    for prefix in ("due", "what is due", "what's due", "what do i have due", "deadlines", "my deadlines"):
        _PHRASES[f"{prefix} {period}"] = ("all", period)
for phrase, period in (("due ngayon", "today"), ("due bukas", "tomorrow"),
                       ("due ngayong linggo", "this week"), ("due sa susunod na linggo", "next week")):
    for prefix in ("", "ano ang ", "ano ang mga ", "alin ang ", "ano pa ang "):
        _PHRASES[prefix + phrase] = ("all", period)
    for noun, subject in (("tasks", "tasks"), ("documents", "documents"), ("claims", "claims")):
        _PHRASES[f"{noun} ko na {phrase}"] = (subject, period)
        _PHRASES[f"mga {noun} na {phrase}"] = (subject, period)
        _PHRASES[f"mga {noun} ko na {phrase}"] = (subject, period)
        _PHRASES[f"ano ang mga {noun} na {phrase}"] = (subject, period)
for noun, subject in (("tasks", "tasks"), ("documents", "documents"),
                      ("claims", "claims"), ("travel claims", "claims")):
    for prefix in ("", "my "):
        _PHRASES[f"{prefix}overdue {noun}"] = (subject, "overdue")
        for period in _PERIODS:
            _PHRASES[f"{prefix}{noun} due {period}"] = (subject, period)
    for period in _PERIODS:
        for prefix in ("which", "what", "which of my"):
            _PHRASES[f"{prefix} {noun} are due {period}"] = (subject, period)
for phrase in ("overdue", "what's overdue", "what is overdue", "my overdue items"):
    _PHRASES[phrase] = ("all", "overdue")
_PHRASES["overdue claims ko"] = ("claims", "overdue")
_PHRASES["mga overdue na claim ko"] = ("claims", "overdue")

# The palette uses the same vocabulary to keep Enter on results while loading.
PHRASES = tuple(_PHRASES)

# Use the same closed grammar for live Enter and the server. Each combination
# permits exactly one period and a claim deadline or an obligation to file.
# Trip dates alone and unsupported qualifiers stay literal.
_CLAIM_PERIODS = {"today": "today", "tomorrow": "tomorrow", "week": "this week", "next_week": "next week"}
CLAIM_RULES = [
    ([period, *required], ["mine", "trip", "expense", *optional])
    for period in _CLAIM_PERIODS
    for required, optional in (
        (["claim", "due"], ["file", "review", "obligation"]),
        (["claim", "record_due"], ["file", "review", "obligation"]),
        (["claim", "review", "file"], []),
        (["claim", "obligation", "file"], []),
    )
]


def _claim_filter(phrase):
    terms = search_intents.concepts(phrase, deadline=True)
    for required, optional in CLAIM_RULES:
        if terms.issuperset(required) and not terms.difference(required, optional):
            return "claims", _CLAIM_PERIODS[required[0]]
    return None


@dataclass(frozen=True)
class Filter:
    sources: tuple[str, ...]
    subject: str
    period: str
    dates: tuple[str, str] | None = None

    def message(self, format_dates, empty=False):
        if self.subject == "approvals":
            return "No pending approvals for you." if empty else "Waiting for your approval"
        noun = {"all": "items", "tasks": "tasks", "documents": "document steps",
                "claims": "travel claims"}[self.subject]
        if self.period == "overdue":
            return f"No overdue {noun}." if empty else f"Overdue {noun}"
        span = format_dates(*self.dates)
        return (f"No {noun} due {self.period}" if empty else f"Due {self.period}") + f" ({span})"


def resolve(query, today, scope, category_sources):
    if scope != "all" or len(query) > 120:
        return None
    phrase = " ".join(query.lower().replace("’", "'").split()).removesuffix("?").strip()
    match = _PHRASES.get(phrase) or _claim_filter(phrase)
    if not match:
        return None
    subject, period = match
    sources = _SOURCES[subject]
    if category_sources is not None and not set(sources).intersection(category_sources):
        return None
    if subject == "approvals":
        return Filter(sources, subject, period)
    if period == "overdue":
        start, end = date.min, today - timedelta(days=1)
    elif period in ("today", "tomorrow"):
        start = end = today + timedelta(days=int(period == "tomorrow"))
    else:
        start = today - timedelta(days=today.weekday())
        if period == "next week":
            start += timedelta(days=7)
        end = start + timedelta(days=6)
    return Filter(sources, subject, period, (start.isoformat(), end.isoformat()))
