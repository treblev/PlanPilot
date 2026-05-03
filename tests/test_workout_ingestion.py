from __future__ import annotations

from pathlib import Path

import pytest

from planpilot.ingestion.extractors import GarminHealthFixtureExtractor
from planpilot.ingestion.screenshots import ingest_workout_screenshot
from planpilot.ingestion.validation import validate_workout_candidate
from planpilot.storage.duckdb_store import DuckDBStore


SCREENSHOT_PATH = Path(
    "/Users/vvv/Library/Mobile Documents/com~apple~CloudDocs/PlanPilot/"
    "Screenshot 2026-04-30 at 21.37.42.png"
)


@pytest.mark.skipif(not SCREENSHOT_PATH.exists(), reason="local screenshot fixture missing")
def test_extracts_garmin_health_workout_candidate() -> None:
    candidate = GarminHealthFixtureExtractor().extract_workout(SCREENSHOT_PATH)

    assert candidate.review_payload() == {
        "record_type": "workout",
        "review_status": "needs_review",
        "source_type": "screenshot",
        "source_app": "garmin_health",
        "source_surface": "mobile_app_activity_detail",
        "source_path": str(SCREENSHOT_PATH),
        "source_dimensions": "1206x1470",
        "activity_title": "Chandler Walking",
        "activity_type": "walking",
        "started_at": "2026-04-30T20:29:00-07:00",
        "distance": 1.51,
        "distance_unit": "mi",
        "total_time": "30:29",
        "avg_pace": "20:15",
        "avg_pace_unit": "per_mile",
        "avg_heart_rate_bpm": 104,
        "max_heart_rate_bpm": None,
        "total_calories": 180,
        "notes": None,
    }


@pytest.mark.skipif(not SCREENSHOT_PATH.exists(), reason="local screenshot fixture missing")
def test_validation_accepts_pace_duration_within_tolerance() -> None:
    candidate = GarminHealthFixtureExtractor().extract_workout(SCREENSHOT_PATH)
    validated = validate_workout_candidate(candidate)

    assert not any(
        finding.code == "pace_duration_mismatch"
        for finding in validated.validation_findings
    )
    assert any(
        finding.code == "inferred_field"
        for finding in validated.validation_findings
    )


@pytest.mark.skipif(not SCREENSHOT_PATH.exists(), reason="local screenshot fixture missing")
def test_valid_candidates_are_auto_approved(tmp_path: Path) -> None:
    store = DuckDBStore(tmp_path / "planpilot.duckdb")
    candidate = ingest_workout_screenshot(SCREENSHOT_PATH, store)

    assert candidate.review_status == "approved"
    assert [workout.id for workout in store.list_trusted_workouts()] == [candidate.id]


@pytest.mark.skipif(not SCREENSHOT_PATH.exists(), reason="local screenshot fixture missing")
def test_auto_approval_can_be_disabled_for_manual_review(tmp_path: Path) -> None:
    store = DuckDBStore(tmp_path / "planpilot.duckdb")
    candidate = ingest_workout_screenshot(
        SCREENSHOT_PATH,
        store,
        auto_approve_valid=False,
    )

    assert candidate.review_status == "needs_review"
    assert store.list_trusted_workouts() == []


@pytest.mark.skipif(not SCREENSHOT_PATH.exists(), reason="local screenshot fixture missing")
def test_duplicate_ingest_requires_review(tmp_path: Path) -> None:
    store = DuckDBStore(tmp_path / "planpilot.duckdb")
    first = ingest_workout_screenshot(SCREENSHOT_PATH, store)
    second = ingest_workout_screenshot(SCREENSHOT_PATH, store)

    assert first.review_status == "approved"
    assert second.review_status == "needs_review"
    assert any(
        finding.code == "possible_duplicate"
        for finding in second.validation_findings
    )
    assert len(store.list_trusted_workouts()) == 1


@pytest.mark.skipif(not SCREENSHOT_PATH.exists(), reason="local screenshot fixture missing")
def test_duplicate_detection_flags_matching_candidate() -> None:
    existing = GarminHealthFixtureExtractor().extract_workout(SCREENSHOT_PATH)
    duplicate = GarminHealthFixtureExtractor().extract_workout(SCREENSHOT_PATH)

    validated = validate_workout_candidate(duplicate, [existing])

    assert any(
        finding.code == "possible_duplicate"
        for finding in validated.validation_findings
    )
