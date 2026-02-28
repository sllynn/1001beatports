# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

1001beatports bridges two websites:
- **1001Tracklists** (1001tracklists.com) — a platform where listeners document tracks played in DJ sets
- **Beatport** (beatport.com) — a music streaming/purchase site with Rekordbox DJ software integration

Given a 1001Tracklists tracklist ID (e.g. `1v7qu3n9`), the app:
1. Creates a new playlist in Beatport
2. Iterates through documented tracks from the 1001Tracklists tracklist
3. Searches Beatport for each track and adds matches to the new playlist

## Architecture

```
src/beatports/
  cli.py        # Click entrypoint + Rich progress display
  scraper.py    # Playwright-based 1001Tracklists scraper (handles Cloudflare Turnstile)
  beatport.py   # Beatport API v4 client (httpx + OAuth 2.0)
  matcher.py    # Two-pass track matching with string normalization
  models.py     # Shared dataclasses (ScrapedTrack, BeatportTrack, MatchResult, TracklistInfo)
tests/
  test_matcher.py
```

## Commands

- `uv run beatports <tracklist_id>` — create a Beatport playlist from a 1001Tracklists tracklist
- `uv run beatports <tracklist_id> --dry-run` — scrape + match without creating a playlist
- `uv run beatports <tracklist_id> --no-headless` — show browser (if Turnstile blocks headless)
- `uv run pytest tests/` — run unit tests

## Key Technical Details

- **1001Tracklists scraping**: Playwright + Chromium; waits for `div.tlpTog` selector (Turnstile resolution); parses `.trackValue` spans
- **Beatport auth**: 3-step OAuth (login → authorize → token exchange) using client ID `0GIvkCltVIuPkkwSJHp6NDb3s0potTjLBQr388Dd`
- **Track matching**: Pass 1 searches full "artist title"; Pass 2 strips remix/feat info and retries; validates artist word overlap
- **Credentials**: stored in `.env` as `BEATPORT_USERNAME` and `BEATPORT_PASSWORD`
