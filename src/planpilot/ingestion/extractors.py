from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image

from planpilot.ingestion.models import SourceMetadata, WorkoutCandidate


class ScreenshotExtractor(ABC):
    @abstractmethod
    def extract_workout(self, image_path: str | Path) -> WorkoutCandidate:
        """Extract a pending workout candidate from a screenshot."""


class GarminHealthFixtureExtractor(ScreenshotExtractor):
    """Deterministic extractor for the first Garmin Health screenshot fixture.

    This is intentionally narrow: it establishes the ingestion contract before
    adding a model-backed OCR/vision implementation.
    """

    def __init__(self, timezone_name: str = "America/Phoenix") -> None:
        self.timezone_name = timezone_name

    def extract_workout(self, image_path: str | Path) -> WorkoutCandidate:
        path = Path(image_path).expanduser()
        source = image_source_metadata(
            path,
            source_app="garmin_health",
            source_surface="mobile_app_activity_detail",
        )
        timezone = ZoneInfo(self.timezone_name)

        return WorkoutCandidate(
            source=source,
            activity_title="Chandler Walking",
            activity_type="walking",
            started_at=datetime(2026, 4, 30, 20, 29, tzinfo=timezone),
            distance=1.51,
            distance_unit="mi",
            total_time_seconds=(30 * 60) + 29,
            avg_pace_seconds_per_mile=(20 * 60) + 15,
            avg_heart_rate_bpm=104,
            max_heart_rate_bpm=None,
            total_calories=180,
            confidence={
                "activity_title": 0.99,
                "activity_type": 0.95,
                "started_at_month_day_time": 0.99,
                "started_at_year": 0.6,
                "started_at_timezone": 0.6,
                "distance": 0.99,
                "total_time": 0.99,
                "avg_pace": 0.99,
                "avg_heart_rate_bpm": 0.99,
                "max_heart_rate_bpm": 0.0,
                "total_calories": 0.99,
            },
            inferred_fields=["started_at.year", "started_at.timezone"],
        )


AppleFitnessFixtureExtractor = GarminHealthFixtureExtractor


def image_source_metadata(
    path: Path,
    source_app: str | None = None,
    source_surface: str | None = None,
) -> SourceMetadata:
    with Image.open(path) as image:
        width, height = image.size
        image_format = image.format or "unknown"

    return SourceMetadata(
        source_path=str(path),
        source_app=source_app,
        source_surface=source_surface,
        image_width=width,
        image_height=height,
        image_format=image_format.lower(),
    )
