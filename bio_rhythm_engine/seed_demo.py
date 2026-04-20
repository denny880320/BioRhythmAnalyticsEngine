from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .database import get_conn


def seed_demo_data() -> None:
    now = datetime.now(tz=timezone.utc).replace(minute=0, second=0, microsecond=0)
    with get_conn() as conn:
        conn.execute("DELETE FROM RecallQueue")
        conn.execute("DELETE FROM HourlyBioAggregates")
        conn.execute("DELETE FROM QuizAttempts")
        conn.execute("DELETE FROM SprintSessions")
        conn.execute("DELETE FROM ModuleDifficultyBaseline")
        conn.execute("DELETE FROM AgentProfiles")

        conn.executemany(
            """
            INSERT INTO AgentProfiles (agent_id, branch_id, calculated_peak_hour, calculated_peak_day, total_modules_completed)
            VALUES (?, ?, NULL, NULL, 0)
            """,
            [
                ("A001", "BR-TPE",),
                ("A002", "BR-TPE",),
                ("A003", "BR-TPE",),
            ],
        )

        conn.executemany(
            """
            INSERT INTO ModuleDifficultyBaseline (module_id, average_completion_time, average_pass_rate)
            VALUES (?, ?, ?)
            """,
            [
                ("M-COMPLIANCE", 420.0, 0.80),
                ("M-ULIP", 480.0, 0.70),
                ("M-RETIRE", 360.0, 0.85),
            ],
        )

        quiz_rows = []
        for i in range(14):
            dt = now - timedelta(days=i)
            quiz_rows.extend(
                [
                    ("A001", "M-COMPLIANCE", dt - timedelta(minutes=8), dt, 0.95, 0),
                    ("A001", "M-ULIP", dt - timedelta(minutes=9), dt + timedelta(hours=1), 0.88, 1),
                    ("A002", "M-ULIP", dt - timedelta(minutes=12), dt + timedelta(hours=3), 0.68, 3),
                ]
            )

        conn.executemany(
            """
            INSERT INTO QuizAttempts (agent_id, module_id, started_at, completed_at, accuracy, tab_switches)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (a, m, s.isoformat(), c.isoformat(), acc, tabs)
                for a, m, s, c, acc, tabs in quiz_rows
            ],
        )

        sprint_rows = []
        for i in range(14):
            dt = now - timedelta(days=i)
            sprint_rows.extend(
                [
                    (
                        "A001",
                        "M-RETIRE",
                        (dt - timedelta(minutes=7)).isoformat(),
                        dt.isoformat(),
                        420,
                        1,
                    ),
                    (
                        "A002",
                        "M-RETIRE",
                        (dt - timedelta(minutes=9)).isoformat(),
                        dt.isoformat(),
                        540,
                        6,
                    ),
                ]
            )

        conn.executemany(
            """
            INSERT INTO SprintSessions (agent_id, module_id, started_at, completed_at, completion_seconds, interactions_count)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            sprint_rows,
        )
        conn.commit()

