from __future__ import annotations

import json
from pathlib import Path

import duckdb

from planpilot.ingestion.models import ReviewStatus, WorkoutCandidate


class DuckDBStore:
    def __init__(self, db_path: str | Path = "data/planpilot.duckdb") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = duckdb.connect(str(self.db_path))
        self.ensure_schema()

    def ensure_schema(self) -> None:
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS candidate_records (
                id VARCHAR PRIMARY KEY,
                record_type VARCHAR NOT NULL,
                review_status VARCHAR NOT NULL,
                source_type VARCHAR NOT NULL,
                source_path VARCHAR NOT NULL,
                source_dimensions VARCHAR NOT NULL,
                extracted_at TIMESTAMP NOT NULL,
                payload_json VARCHAR NOT NULL,
                confidence_json VARCHAR NOT NULL,
                validation_json VARCHAR NOT NULL
            )
            """
        )
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS trusted_workouts (
                id VARCHAR PRIMARY KEY,
                candidate_id VARCHAR NOT NULL,
                approved_at TIMESTAMP DEFAULT now(),
                payload_json VARCHAR NOT NULL
            )
            """
        )

    def save_candidate(self, candidate: WorkoutCandidate) -> None:
        payload_json = candidate.model_dump_json()
        confidence_json = json.dumps(candidate.confidence)
        validation_json = json.dumps(
            [finding.model_dump(mode="json") for finding in candidate.validation_findings]
        )

        self.connection.execute(
            """
            INSERT OR REPLACE INTO candidate_records (
                id,
                record_type,
                review_status,
                source_type,
                source_path,
                source_dimensions,
                extracted_at,
                payload_json,
                confidence_json,
                validation_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                candidate.id,
                candidate.record_type,
                candidate.review_status,
                candidate.source.source_type,
                candidate.source.source_path,
                candidate.source.source_dimensions,
                candidate.source.extracted_at,
                payload_json,
                confidence_json,
                validation_json,
            ],
        )

    def get_candidate(self, candidate_id: str) -> WorkoutCandidate | None:
        row = self.connection.execute(
            "SELECT payload_json FROM candidate_records WHERE id = ?",
            [candidate_id],
        ).fetchone()
        if row is None:
            return None
        return WorkoutCandidate.model_validate_json(row[0])

    def list_candidates(self) -> list[WorkoutCandidate]:
        rows = self.connection.execute(
            """
            SELECT payload_json
            FROM candidate_records
            ORDER BY extracted_at DESC
            """
        ).fetchall()
        return [WorkoutCandidate.model_validate_json(row[0]) for row in rows]

    def approve_candidate(self, candidate_id: str) -> WorkoutCandidate:
        candidate = self.get_candidate(candidate_id)
        if candidate is None:
            raise ValueError(f"Candidate not found: {candidate_id}")

        candidate.review_status = ReviewStatus.APPROVED
        self.save_candidate(candidate)
        self.connection.execute(
            """
            INSERT OR REPLACE INTO trusted_workouts (
                id,
                candidate_id,
                payload_json
            )
            VALUES (?, ?, ?)
            """,
            [
                f"trusted-{candidate.id}",
                candidate.id,
                candidate.model_dump_json(),
            ],
        )
        return candidate

    def list_trusted_workouts(self) -> list[WorkoutCandidate]:
        rows = self.connection.execute(
            "SELECT payload_json FROM trusted_workouts ORDER BY approved_at DESC"
        ).fetchall()
        return [WorkoutCandidate.model_validate_json(row[0]) for row in rows]
