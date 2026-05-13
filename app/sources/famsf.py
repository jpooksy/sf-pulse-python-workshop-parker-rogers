"""Fine Arts Museums of SF (de Young + Legion of Honor) calendar scraper."""

from __future__ import annotations

import re

from selectolax.parser import HTMLParser

from app.shared.html import normalize_whitespace
from app.sources.http import fetch_url
from app.storage import NewEvent

FAMSF_URL = "https://www.famsf.org/visit/calendar"

_GENERIC_TITLES: frozenset[str] = frozenset(
    {
        "calendar",
        "events",
        "visit",
        "exhibitions",
        "tickets",
        "membership",
        "donate",
        "shop",
        "home",
        "menu",
        "search",
        "subscribe",
        "browse",
    }
)

_DATE_RE = re.compile(
    r"(?:January|February|March|April|May|June|July|August|September|"
    r"October|November|December)[^,\n]*\d{4}|"
    r"\d{1,2}/\d{1,2}/\d{2,4}",
    re.IGNORECASE,
)


def _is_generic_title(title: str) -> bool:
    return title.lower() in _GENERIC_TITLES or len(title) < 4


def _location_from_text(text: str, default_location: str) -> str:
    lower = text.lower()
    if "de young" in lower:
        return "de Young Museum"
    if "legion of honor" in lower:
        return "Legion of Honor"
    return default_location


def parse_museum_events(
    html: str, source_url: str, default_location: str
) -> list[NewEvent]:
    """Shared parser for FAMSF + Cal Academy event pages.

    Picks up heading text paired with a nearby date string. Skips generic
    navigation labels.
    """
    if not html:
        return []
    tree = HTMLParser(html)
    results: list[NewEvent] = []
    seen: set[str] = set()

    headings = tree.css("h1, h2, h3, h4")
    for node in headings:
        title = normalize_whitespace(node.text(separator=" "))
        if not title or _is_generic_title(title):
            continue

        date_text = ""
        location = default_location
        cursor = node.parent
        depth = 0
        while cursor is not None and depth < 4:
            block_text = normalize_whitespace(cursor.text(separator=" "))
            match = _DATE_RE.search(block_text)
            if match:
                date_text = match.group(0).strip()
                location = _location_from_text(block_text, default_location)
                break
            cursor = cursor.parent
            depth += 1

        if not date_text:
            continue

        key = f"{title.lower()}|{date_text.lower()}"
        if key in seen:
            continue
        seen.add(key)

        results.append(
            NewEvent(
                title=title,
                location=location,
                date=date_text,
                source_url=source_url,
            )
        )

    return results


async def fetch_famsf_events() -> list[NewEvent]:
    """Fetch FAMSF calendar HTML and parse event cards."""
    html = await fetch_url(FAMSF_URL)
    return parse_museum_events(html, FAMSF_URL, "de Young Museum")
