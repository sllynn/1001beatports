from __future__ import annotations

import os
import re

from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

from beatports.models import ScrapedTrack, TracklistInfo

BROWSER_DATA_DIR = os.path.expanduser("~/.beatports-browser")


def scrape_tracklist(tracklist_id: str, headless: bool = True) -> TracklistInfo:
    """Scrape a 1001Tracklists tracklist page using Playwright.

    Uses playwright-stealth to bypass Cloudflare Turnstile, with a persistent
    browser context so challenge cookies survive across runs.
    """
    url = f"https://www.1001tracklists.com/tracklist/{tracklist_id}/"

    stealth = Stealth(
        navigator_platform_override="MacIntel",
        navigator_vendor_override="Google Inc.",
    )

    with sync_playwright() as p:
        stealth.hook_playwright_context(p)

        context = p.chromium.launch_persistent_context(
            BROWSER_DATA_DIR,
            headless=headless,
            channel="chrome",
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(url, wait_until="domcontentloaded")

        # Wait for track items — means Turnstile resolved and page loaded
        page.wait_for_selector("div.tlpTog", timeout=60_000)

        # Extract tracklist metadata from page title
        # Pattern: "DJ @ Event, Date | 1001Tracklists"
        title, dj_name = _parse_page_title(page.title())

        # Extract tracks
        track_elements = page.query_selector_all("div.tlpTog")
        tracks: list[ScrapedTrack] = []

        for i, el in enumerate(track_elements, start=1):
            # Skip hidden/duplicate entries
            classes = el.get_attribute("class") or ""
            if "tgHid" in classes:
                continue

            track_value = el.query_selector(".trackValue")
            if not track_value:
                continue

            raw_text = track_value.text_content()
            if not raw_text:
                continue

            raw_text = raw_text.strip()

            # Skip unknown/ID tracks
            if raw_text in ("ID", "ID - ID"):
                continue

            parsed = _parse_track_text(raw_text, i)
            if parsed:
                tracks.append(parsed)

        context.close()

    # Re-number positions sequentially
    for i, track in enumerate(tracks, start=1):
        track.position = i

    return TracklistInfo(
        tracklist_id=tracklist_id,
        title=title,
        dj_name=dj_name,
        tracks=tracks,
    )


def _parse_page_title(page_title: str) -> tuple[str, str]:
    """Parse DJ name and event title from the page title string."""
    # Strip " | 1001Tracklists" suffix
    title = page_title.split(" | ")[0].strip()

    # Try to split "DJ @ Event, Date"
    if " @ " in title:
        dj_name, event = title.split(" @ ", 1)
        return event.strip(), dj_name.strip()

    return title, ""


def _parse_track_text(raw: str, position: int) -> ScrapedTrack | None:
    """Parse 'Artist - Title' text into a ScrapedTrack."""
    is_mashup = False

    # Mashup indicator: starts with "w/"
    if raw.startswith("w/"):
        is_mashup = True
        raw = raw[2:].strip()

    # Split on " - " to separate artist and title
    if " - " not in raw:
        return None

    artist, title = raw.split(" - ", 1)
    artist = artist.strip()
    title = title.strip()

    if not artist or not title:
        return None

    return ScrapedTrack(
        position=position,
        artist=artist,
        title=title,
        is_mashup=is_mashup,
    )
