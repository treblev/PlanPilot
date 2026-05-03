from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from planpilot.ingestion.screenshots import ingest_workout_screenshot
from planpilot.storage.duckdb_store import DuckDBStore


app = typer.Typer(help="PlanPilot local ingestion commands.")
console = Console()


def _store(db: Path) -> DuckDBStore:
    return DuckDBStore(db)


@app.command()
def ingest(
    screenshot_path: Path,
    db: Path = typer.Option(Path("data/planpilot.duckdb"), help="DuckDB path."),
) -> None:
    """Parse a workout screenshot into a pending candidate record."""
    candidate = ingest_workout_screenshot(screenshot_path, _store(db))
    console.print_json(data=candidate.review_payload())
    if candidate.validation_findings:
        console.print()
        _print_findings(candidate.validation_findings)


@app.command("list-candidates")
def list_candidates(
    db: Path = typer.Option(Path("data/planpilot.duckdb"), help="DuckDB path."),
) -> None:
    """List candidate records awaiting review."""
    candidates = _store(db).list_candidates()
    table = Table(title="Candidate Records")
    table.add_column("ID")
    table.add_column("Status")
    table.add_column("Workout")
    table.add_column("Started")
    table.add_column("Distance")
    table.add_column("Duration")

    for candidate in candidates:
        table.add_row(
            candidate.id,
            str(candidate.review_status),
            candidate.activity_title,
            candidate.started_at.isoformat(),
            f"{candidate.distance:g} {candidate.distance_unit}",
            candidate.total_time,
        )

    console.print(table)


@app.command()
def approve(
    candidate_id: str,
    db: Path = typer.Option(Path("data/planpilot.duckdb"), help="DuckDB path."),
) -> None:
    """Approve a candidate and promote it to trusted planning data."""
    candidate = _store(db).approve_candidate(candidate_id)
    console.print(f"Approved candidate {candidate.id}")


@app.command("trusted")
def trusted(
    db: Path = typer.Option(Path("data/planpilot.duckdb"), help="DuckDB path."),
) -> None:
    """List approved trusted workouts."""
    workouts = _store(db).list_trusted_workouts()
    table = Table(title="Trusted Workouts")
    table.add_column("Candidate ID")
    table.add_column("Workout")
    table.add_column("Started")
    table.add_column("Distance")
    table.add_column("Duration")

    for workout in workouts:
        table.add_row(
            workout.id,
            workout.activity_title,
            workout.started_at.isoformat(),
            f"{workout.distance:g} {workout.distance_unit}",
            workout.total_time,
        )

    console.print(table)


def _print_findings(findings: list[object]) -> None:
    table = Table(title="Validation Findings")
    table.add_column("Severity")
    table.add_column("Code")
    table.add_column("Field")
    table.add_column("Message")

    for finding in findings:
        table.add_row(
            str(finding.severity),
            finding.code,
            finding.field or "",
            finding.message,
        )

    console.print(table)


if __name__ == "__main__":
    app()
