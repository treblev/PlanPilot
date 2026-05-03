from __future__ import annotations

from pathlib import Path

from planpilot.ingestion.extractors import (
    GarminHealthFixtureExtractor,
    ScreenshotExtractor,
)
from planpilot.ingestion.models import WorkoutCandidate
from planpilot.ingestion.validation import (
    has_blocking_findings,
    validate_workout_candidate,
)
from planpilot.storage.duckdb_store import DuckDBStore


def ingest_workout_screenshot(
    screenshot_path: str | Path,
    store: DuckDBStore,
    extractor: ScreenshotExtractor | None = None,
    auto_approve_valid: bool = True,
) -> WorkoutCandidate:
    extractor = extractor or GarminHealthFixtureExtractor()
    existing_candidates = store.list_candidates()
    candidate = extractor.extract_workout(screenshot_path)
    candidate = validate_workout_candidate(candidate, existing_candidates)
    store.save_candidate(candidate)
    if auto_approve_valid and not has_blocking_findings(candidate):
        candidate = store.approve_candidate(candidate.id)
    return candidate
