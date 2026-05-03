from __future__ import annotations

from collections.abc import Iterable

from planpilot.ingestion.models import (
    ValidationFinding,
    ValidationSeverity,
    WorkoutCandidate,
)


PACE_TOLERANCE_SECONDS = 15
REQUIRED_FIELDS = {
    "activity_title",
    "activity_type",
    "started_at",
    "distance",
    "distance_unit",
    "total_time_seconds",
    "avg_pace_seconds_per_mile",
}


def validate_workout_candidate(
    candidate: WorkoutCandidate,
    existing_candidates: Iterable[WorkoutCandidate] = (),
) -> WorkoutCandidate:
    findings: list[ValidationFinding] = []

    findings.extend(_missing_field_findings(candidate))
    findings.extend(_pace_consistency_findings(candidate))
    findings.extend(_inferred_field_findings(candidate))
    findings.extend(_low_confidence_findings(candidate))
    findings.extend(_duplicate_findings(candidate, existing_candidates))

    candidate.validation_findings = findings
    return candidate


def has_blocking_findings(candidate: WorkoutCandidate) -> bool:
    return any(
        finding.severity == ValidationSeverity.ERROR
        for finding in candidate.validation_findings
    )


def _missing_field_findings(candidate: WorkoutCandidate) -> list[ValidationFinding]:
    findings: list[ValidationFinding] = []
    required_values = {
        "activity_title": candidate.activity_title,
        "activity_type": candidate.activity_type,
        "started_at": candidate.started_at,
        "distance": candidate.distance,
        "distance_unit": candidate.distance_unit,
        "total_time_seconds": candidate.total_time_seconds,
        "avg_pace_seconds_per_mile": candidate.avg_pace_seconds_per_mile,
    }

    for field, value in required_values.items():
        if value in (None, ""):
            findings.append(
                ValidationFinding(
                    code="missing_required_field",
                    severity=ValidationSeverity.ERROR,
                    field=field,
                    message=f"Missing required workout field: {field}.",
                )
            )

    if candidate.distance <= 0:
        findings.append(
            ValidationFinding(
                code="impossible_distance",
                severity=ValidationSeverity.ERROR,
                field="distance",
                message="Workout distance must be greater than zero.",
            )
        )

    if candidate.total_time_seconds <= 0:
        findings.append(
            ValidationFinding(
                code="impossible_duration",
                severity=ValidationSeverity.ERROR,
                field="total_time_seconds",
                message="Workout duration must be greater than zero.",
            )
        )

    return findings


def _pace_consistency_findings(candidate: WorkoutCandidate) -> list[ValidationFinding]:
    expected_duration = round(
        candidate.distance * candidate.avg_pace_seconds_per_mile
    )
    delta = abs(expected_duration - candidate.total_time_seconds)

    if delta <= PACE_TOLERANCE_SECONDS:
        return []

    return [
        ValidationFinding(
            code="pace_duration_mismatch",
            severity=ValidationSeverity.WARNING,
            field="avg_pace_seconds_per_mile",
            message=(
                "Distance, average pace, and total time differ by "
                f"{delta} seconds."
            ),
        )
    ]


def _inferred_field_findings(candidate: WorkoutCandidate) -> list[ValidationFinding]:
    return [
        ValidationFinding(
            code="inferred_field",
            severity=ValidationSeverity.WARNING,
            field=field,
            message=f"{field} was inferred and should be reviewed.",
        )
        for field in candidate.inferred_fields
    ]


def _low_confidence_findings(candidate: WorkoutCandidate) -> list[ValidationFinding]:
    findings: list[ValidationFinding] = []
    for field, confidence in candidate.confidence.items():
        value = getattr(candidate, field, None)
        if confidence < 0.75 and (field in REQUIRED_FIELDS or value is not None):
            findings.append(
                ValidationFinding(
                    code="low_confidence",
                    severity=ValidationSeverity.WARNING,
                    field=field,
                    message=(
                        f"{field} has extraction confidence "
                        f"{confidence:.2f}."
                    ),
                )
            )
    return findings


def _duplicate_findings(
    candidate: WorkoutCandidate,
    existing_candidates: Iterable[WorkoutCandidate],
) -> list[ValidationFinding]:
    for existing in existing_candidates:
        if existing.id == candidate.id:
            continue
        if _same_workout(candidate, existing):
            return [
                ValidationFinding(
                    code="possible_duplicate",
                    severity=ValidationSeverity.ERROR,
                    message="A workout with the same type, start time, distance, and duration already exists.",
                )
            ]
    return []


def _same_workout(left: WorkoutCandidate, right: WorkoutCandidate) -> bool:
    return (
        left.activity_type == right.activity_type
        and left.started_at == right.started_at
        and left.distance == right.distance
        and left.distance_unit == right.distance_unit
        and left.total_time_seconds == right.total_time_seconds
    )
