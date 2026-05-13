"""Funcheap SF events scraper — RSS-based."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime

from app.shared.dates import normalize_date_text
from app.shared.html import decode_html_entities, normalize_whitespace
from app.sources.rss import fetch_rss
from app.storage import NewEvent

FUNCHEAP_RSS = "https://sf.funcheap.com/feed/"
_MAX_AGE_DAYS = 60

_TITLE_DATE_RE = re.compile(
    r"\s*\(([A-Za-z]+ \d{1,2}(?:[–-]\d{1,2})?(?:,?\s*\d{4})?)\)\s*$"
)
_GENERIC_TITLE_RE = re.compile(
    r"^(things to do|free things|sf events|cheap thrills|guide)\b",
    re.IGNORECASE,
)
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def _strip_html(html: str) -> str:
    cleaned = _TAG_RE.sub(" ", html or "")
    return normalize_whitespace(decode_html_entities(cleaned))


def _parse_pub_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def _format_pub_date(value: datetime) -> str:
    return value.strftime("%B %-d, %Y")


def normalize_funcheap_title_and_date(
    title: str, pub_date_text: str
) -> tuple[str, str]:
    """Strip embedded date from titles like 'Event Name (April 5, 2026)' and
    prefer it over the RSS pubDate when more specific."""
    match = _TITLE_DATE_RE.search(title)
    if not match:
        return title.strip(), pub_date_text
    embedded = match.group(1).strip()
    cleaned_title = _TITLE_DATE_RE.sub("", title).strip()
    return cleaned_title, normalize_date_text(embedded)


def _is_generic_title(title: str) -> bool:
    return bool(_GENERIC_TITLE_RE.search(title))


async def fetch_funcheap_events() -> list[NewEvent]:
    """Fetch SF Funcheap RSS, parse <item> tags, normalize dates from titles."""
    items = await fetch_rss(FUNCHEAP_RSS)
    cutoff = datetime.now(UTC) - timedelta(days=_MAX_AGE_DAYS)
    results: list[NewEvent] = []
    seen: set[str] = set()

    for item in items:
        if not item.title:
            continue
        parsed_pub = _parse_pub_date(item.pub_date)
        if parsed_pub is not None and parsed_pub < cutoff:
            continue

        pub_text = (
            _format_pub_date(parsed_pub) if parsed_pub is not None else (item.pub_date or "")
        )
        title, date_text = normalize_funcheap_title_and_date(item.title, pub_text)
        if len(title) < 3 or _is_generic_title(title):
            continue

        description = _strip_html(item.description or "")
        # Drop the trailing "appeared first on funcheap" footer if present.
        footer_idx = description.lower().find("appeared first on")
        if footer_idx != -1:
            description = description[:footer_idx].strip()

        date_norm = date_text.strip() or "TBD"

        key = f"{title.lower()}|{date_norm.lower()}"
        if key in seen:
            continue
        seen.add(key)

        results.append(
            NewEvent(
                title=title,
                location="San Francisco",
                date=date_norm,
                description=description or None,
                source_url=item.link or None,
            )
        )

    return results
