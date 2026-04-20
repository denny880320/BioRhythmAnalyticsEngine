from __future__ import annotations

import os

from flask import Flask, jsonify, render_template, request

from bio_rhythm_engine.aggregation import run_hourly_aggregation
from bio_rhythm_engine.database import get_conn, init_db
from bio_rhythm_engine.seed_demo import seed_demo_data
from bio_rhythm_engine.service import get_actionable_insight, get_heatmap_with_fallback

app = Flask(__name__)


def bootstrap() -> None:
    init_db()
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(1) AS c FROM AgentProfiles").fetchone()["c"]
    if count == 0:
        seed_demo_data()
    run_hourly_aggregation()


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/agents")
def agents():
    branch_id = request.args.get("branch_id", "BR-TPE")
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT agent_id FROM AgentProfiles WHERE branch_id = ? ORDER BY agent_id",
            (branch_id,),
        ).fetchall()
    return jsonify([row["agent_id"] for row in rows])


@app.get("/api/heatmap")
def heatmap():
    branch_id = request.args.get("branch_id", "BR-TPE")
    agent_id = request.args.get("agent_id")
    payload = get_heatmap_with_fallback(branch_id=branch_id, agent_id=agent_id if agent_id else None)
    return jsonify(payload)


@app.get("/api/insight")
def insight():
    agent_id = request.args.get("agent_id", "")
    if not agent_id:
        return jsonify({"message": "Please choose an agent to view insight."})
    return jsonify({"message": get_actionable_insight(agent_id)})


@app.post("/api/recompute")
def recompute():
    run_hourly_aggregation()
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    bootstrap()
    port = int(os.getenv("PORT", "5050"))
    app.run(host="127.0.0.1", port=port, debug=True)

