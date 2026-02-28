from __future__ import annotations

import sys

import click
from dotenv import load_dotenv
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, MofNCompleteColumn
from rich.table import Table

from beatports.beatport import BeatportClient
from beatports.matcher import match_tracks
from beatports.models import MatchResult
from beatports.scraper import scrape_tracklist

console = Console()


@click.command()
@click.argument("tracklist_id")
@click.option("--playlist-name", default=None, help="Custom playlist name (default: tracklist title)")
@click.option("--dry-run", is_flag=True, help="Scrape and match tracks without creating a playlist")
@click.option("--headless", is_flag=True, help="Run browser in headless mode (Turnstile may block this)")
def main(tracklist_id: str, playlist_name: str | None, dry_run: bool, headless: bool) -> None:
    """Create a Beatport playlist from a 1001Tracklists tracklist.

    TRACKLIST_ID is the 1001Tracklists tracklist identifier (e.g. 1v7qu3n9).
    """
    import os

    load_dotenv()

    username = os.environ.get("BEATPORT_USERNAME")
    password = os.environ.get("BEATPORT_PASSWORD")

    if not username or not password:
        console.print("[red]Error:[/] BEATPORT_USERNAME and BEATPORT_PASSWORD must be set in .env")
        sys.exit(2)

    # Step 1: Scrape tracklist
    with console.status("[bold cyan]Scraping tracklist from 1001Tracklists..."):
        try:
            tracklist = scrape_tracklist(tracklist_id, headless=headless)
        except Exception as e:
            console.print(f"[red]Scraping failed:[/] {e}")
            sys.exit(2)

    console.print(f"[green]Scraped {len(tracklist.tracks)} tracks[/] from [bold]{tracklist.title}[/]")
    if tracklist.dj_name:
        console.print(f"  DJ: {tracklist.dj_name}")

    if not tracklist.tracks:
        console.print("[yellow]No tracks found — nothing to do.[/]")
        sys.exit(2)

    # Step 2: Authenticate with Beatport
    client = BeatportClient(username, password)
    with console.status("[bold cyan]Authenticating with Beatport..."):
        try:
            client.authenticate()
        except Exception as e:
            console.print(f"[red]Beatport auth failed:[/] {e}")
            sys.exit(2)

    console.print("[green]Authenticated with Beatport[/]")

    # Step 3: Match tracks
    results: list[MatchResult] = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[bold cyan]Matching tracks..."),
        BarColumn(),
        MofNCompleteColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Matching", total=len(tracklist.tracks))

        def on_progress(result: MatchResult) -> None:
            progress.advance(task)

        results = match_tracks(tracklist.tracks, client, on_progress=on_progress)

    # Step 4: Display results
    matched = [r for r in results if r.beatport_match]
    unmatched = [r for r in results if not r.beatport_match]

    _print_summary(results)

    # Step 5: Create playlist (unless dry run)
    if dry_run:
        console.print(f"\n[yellow]Dry run — skipping playlist creation.[/]")
    elif matched:
        name = playlist_name or tracklist.title or f"1001TL: {tracklist_id}"
        if tracklist.dj_name and not playlist_name:
            name = f"{tracklist.dj_name} @ {name}"
        # Beatport enforces a 64-character limit on playlist names
        if len(name) > 64:
            name = name[:61] + "..."

        try:
            playlist_id = client.create_playlist(name)
            track_ids = [r.beatport_match.id for r in matched]
            client.add_tracks_to_playlist(playlist_id, track_ids)
            console.print(f"\n[green]Created playlist:[/] [bold]{name}[/] ({len(track_ids)} tracks)")
        except Exception as e:
            console.print(f"\n[red]Failed to create playlist:[/] {e}")
            sys.exit(2)
    else:
        console.print("\n[yellow]No tracks matched — skipping playlist creation.[/]")

    client.close()

    # Exit codes
    if not matched:
        sys.exit(1)
    elif unmatched:
        sys.exit(1)
    else:
        sys.exit(0)


def _print_summary(results: list[MatchResult]) -> None:
    """Print a Rich table summarizing match results."""
    table = Table(title="Track Matching Results")
    table.add_column("#", style="dim", width=4)
    table.add_column("Artist")
    table.add_column("Title")
    table.add_column("Status")
    table.add_column("Beatport Match")

    for r in results:
        pos = str(r.scraped.position)
        artist = r.scraped.artist
        title = r.scraped.title

        if r.beatport_match:
            status = "[green]matched[/]"
            bp = f"{', '.join(r.beatport_match.artists)} - {r.beatport_match.name}"
            if r.beatport_match.mix_name:
                bp += f" ({r.beatport_match.mix_name})"
        else:
            status = "[red]unmatched[/]"
            bp = ""

        table.add_row(pos, artist, title, status, bp)

    console.print()
    console.print(table)

    matched = sum(1 for r in results if r.beatport_match)
    total = len(results)
    console.print(f"\n[bold]{matched}/{total}[/] tracks matched")
