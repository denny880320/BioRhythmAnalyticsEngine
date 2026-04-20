from __future__ import annotations

from typing import Any, Dict, List, Optional

from .database import get_conn

COLD_START_THRESHOLD = 10


def _cold_start_branch_average(branch_id: str) -> Dict[str, Optional[float]]:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT ROUND(AVG(calculated_peak_hour), 2) AS avg_peak_hour,
                   ROUND(AVG(calculated_peak_day), 2) AS avg_peak_day
            FROM AgentProfiles
            WHERE branch_id = ?
              AND total_modules_completed >= ?
            """,
            (branch_id, COLD_START_THRESHOLD),
        ).fetchone()
    return {"avg_peak_hour": row["avg_peak_hour"], "avg_peak_day": row["avg_peak_day"]}


def get_heatmap(branch_id: str, team_agent_ids: Optional[List[str]] = None, agent_id: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_conn() as conn:
        params: List[Any] = [branch_id]
        where = ["p.branch_id = ?"]

        if agent_id:
            where.append("h.agent_id = ?")
            params.append(agent_id)
        elif team_agent_ids:
            placeholders = ",".join("?" for _ in team_agent_ids)
            where.append(f"h.agent_id IN ({placeholders})")
            params.extend(team_agent_ids)

        query = f"""
            SELECT h.agent_id, h.day_of_week, h.hour_of_day, h.composite_bio_score, h.data_points_count
            FROM HourlyBioAggregates h
            JOIN AgentProfiles p ON p.agent_id = h.agent_id
            WHERE {' AND '.join(where)}
            ORDER BY h.day_of_week, h.hour_of_day
        """
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


def get_heatmap_with_fallback(branch_id: str, agent_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Return heatmap payload with metadata.
    If agent is in cold start (< threshold), return branch-average heatmap rows.
    """
    if not agent_id:
        return {"rows": get_heatmap(branch_id=branch_id), "source": "agent_or_branch"}

    with get_conn() as conn:
        profile = conn.execute(
            """
            SELECT agent_id, branch_id, total_modules_completed
            FROM AgentProfiles
            WHERE agent_id = ?
            """,
            (agent_id,),
        ).fetchone()

    if not profile:
        return {"rows": [], "source": "not_found"}

    if profile["total_modules_completed"] < COLD_START_THRESHOLD:
        with get_conn() as conn:
            rows = conn.execute(
                """
                SELECT h.day_of_week,
                       h.hour_of_day,
                       ROUND(AVG(h.composite_bio_score), 2) AS composite_bio_score,
                       SUM(h.data_points_count) AS data_points_count
                FROM HourlyBioAggregates h
                JOIN AgentProfiles p ON p.agent_id = h.agent_id
                WHERE p.branch_id = ?
                  AND p.total_modules_completed >= ?
                GROUP BY h.day_of_week, h.hour_of_day
                ORDER BY h.day_of_week, h.hour_of_day
                """,
                (branch_id, COLD_START_THRESHOLD),
            ).fetchall()
        return {
            "rows": [dict(r) for r in rows],
            "source": "branch_average_fallback",
            "fallback_for_agent_id": agent_id,
        }

    return {"rows": get_heatmap(branch_id=branch_id, agent_id=agent_id), "source": "agent_specific"}


def get_actionable_insight(agent_id: str) -> str:
    with get_conn() as conn:
        profile = conn.execute(
            """
            SELECT agent_id, branch_id, calculated_peak_day, calculated_peak_hour, total_modules_completed
            FROM AgentProfiles
            WHERE agent_id = ?
            """,
            (agent_id,),
        ).fetchone()

    if not profile:
        return f"Agent {agent_id} was not found."

    if profile["total_modules_completed"] < COLD_START_THRESHOLD:
        branch_fallback = _cold_start_branch_average(profile["branch_id"])
        return (
            f"Agent {agent_id} is in cold start ({profile['total_modules_completed']} modules). "
            f"Use branch average rhythm: day={branch_fallback['avg_peak_day']}, hour={branch_fallback['avg_peak_hour']} "
            "until at least 10 modules are completed."
        )

    return (
        f"Agent {agent_id}'s peak cognitive window is day={profile['calculated_peak_day']} "
        f"at hour={profile['calculated_peak_hour']}:00. Schedule complex compliance or ULIP content in this slot."
    )

