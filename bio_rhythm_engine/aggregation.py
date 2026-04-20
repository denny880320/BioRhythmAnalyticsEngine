from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Dict, Tuple

from .database import get_conn
from .retention import spaced_repetition_schedule
from .scoring import compute_bio_score, compute_sprint_bio_score


def _iso_to_dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


def run_hourly_aggregation() -> None:
    with get_conn() as conn:
        module_map = {
            row["module_id"]: row
            for row in conn.execute(
                "SELECT module_id, average_completion_time, average_pass_rate FROM ModuleDifficultyBaseline"
            ).fetchall()
        }

        quiz_rows = conn.execute(
            """
            SELECT q.agent_id, q.module_id, q.completed_at, q.accuracy, q.tab_switches,
                   CAST((julianday(q.completed_at) - julianday(q.started_at)) * 86400 AS INTEGER) AS duration_seconds
            FROM QuizAttempts q
            """
        ).fetchall()

        sprint_rows = conn.execute(
            """
            SELECT agent_id, module_id, completed_at, completion_seconds, interactions_count
            FROM SprintSessions
            """
        ).fetchall()

        buckets: Dict[Tuple[str, int, int], list[float]] = defaultdict(list)
        per_agent_completions: Dict[str, int] = defaultdict(int)

        for row in quiz_rows:
            baseline = module_map.get(row["module_id"])
            if not baseline:
                continue

            completed = _iso_to_dt(row["completed_at"])
            score = compute_bio_score(
                accuracy=row["accuracy"],
                completion_seconds=max(row["duration_seconds"], 1),
                tab_switches=row["tab_switches"],
                baseline_completion_seconds=baseline["average_completion_time"],
                baseline_pass_rate=baseline["average_pass_rate"],
            )
            key = (row["agent_id"], completed.weekday(), completed.hour)
            buckets[key].append(score)
            per_agent_completions[row["agent_id"]] += 1

            for recall in spaced_repetition_schedule(completed, row["accuracy"]):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO RecallQueue (agent_id, module_id, due_at, stage, status)
                    VALUES (?, ?, ?, ?, 'pending')
                    """,
                    (row["agent_id"], row["module_id"], recall.due_at.isoformat(), recall.stage),
                )

        for row in sprint_rows:
            baseline = module_map.get(row["module_id"])
            if not baseline:
                continue

            completed = _iso_to_dt(row["completed_at"])
            score = compute_sprint_bio_score(
                completion_seconds=float(row["completion_seconds"]),
                interactions_count=row["interactions_count"],
                baseline_completion_seconds=baseline["average_completion_time"],
                baseline_pass_rate=baseline["average_pass_rate"],
            )
            key = (row["agent_id"], completed.weekday(), completed.hour)
            buckets[key].append(score)
            per_agent_completions[row["agent_id"]] += 1

            acc_recall = min(1.0, max(0.35, score / 100.0))
            for recall in spaced_repetition_schedule(completed, acc_recall):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO RecallQueue (agent_id, module_id, due_at, stage, status)
                    VALUES (?, ?, ?, ?, 'pending')
                    """,
                    (row["agent_id"], row["module_id"], recall.due_at.isoformat(), recall.stage),
                )

        for (agent_id, day, hour), scores in buckets.items():
            avg = round(sum(scores) / len(scores), 2)
            conn.execute(
                """
                INSERT INTO HourlyBioAggregates (agent_id, day_of_week, hour_of_day, composite_bio_score, data_points_count)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(agent_id, day_of_week, hour_of_day)
                DO UPDATE SET
                    composite_bio_score = excluded.composite_bio_score,
                    data_points_count = excluded.data_points_count
                """,
                (agent_id, day, hour, avg, len(scores)),
            )

        for agent_id, completion_count in per_agent_completions.items():
            conn.execute(
                """
                UPDATE AgentProfiles
                SET total_modules_completed = ?
                WHERE agent_id = ?
                """,
                (completion_count, agent_id),
            )

        conn.execute(
            """
            UPDATE AgentProfiles
            SET
                calculated_peak_day = (
                    SELECT h.day_of_week
                    FROM HourlyBioAggregates h
                    WHERE h.agent_id = AgentProfiles.agent_id
                    ORDER BY h.composite_bio_score DESC, h.data_points_count DESC
                    LIMIT 1
                ),
                calculated_peak_hour = (
                    SELECT h.hour_of_day
                    FROM HourlyBioAggregates h
                    WHERE h.agent_id = AgentProfiles.agent_id
                    ORDER BY h.composite_bio_score DESC, h.data_points_count DESC
                    LIMIT 1
                )
            """
        )

        conn.commit()

