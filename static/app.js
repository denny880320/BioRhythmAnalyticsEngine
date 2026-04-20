const branchInput = document.getElementById("branchId");
const agentSelect = document.getElementById("agentId");
const heatmapEl = document.getElementById("heatmap");
const insightText = document.getElementById("insightText");
const reloadBtn = document.getElementById("reloadBtn");
const recomputeBtn = document.getElementById("recomputeBtn");
const legendLowEl = document.getElementById("legendLow");
const legendHighEl = document.getElementById("legendHigh");
const legendNoteEl = document.getElementById("legendNote");

const DAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

function scoreToColor(score, minScore, maxScore) {
  if (score == null) return "#f3f4f6";
  if (minScore == null || maxScore == null || maxScore <= minScore) return "#fde68a";
  const ratio = Math.max(0, Math.min(1, (score - minScore) / (maxScore - minScore)));
  const red = Math.round(220 * (1 - ratio));
  const green = Math.round(180 * ratio + 60);
  return `rgb(${red}, ${green}, 80)`;
}

async function loadAgents() {
  const branch = branchInput.value.trim();
  const res = await fetch(`/api/agents?branch_id=${encodeURIComponent(branch)}`);
  const agents = await res.json();

  const current = agentSelect.value;
  agentSelect.innerHTML = '<option value="">All agents</option>';
  for (const id of agents) {
    const opt = document.createElement("option");
    opt.value = id;
    opt.textContent = id;
    agentSelect.appendChild(opt);
  }
  agentSelect.value = agents.includes(current) ? current : "";
}

function renderHeatmap(rows) {
  heatmapEl.innerHTML = "";
  const map = new Map();
  const scores = [];
  for (const r of rows) {
    map.set(`${r.day_of_week}-${r.hour_of_day}`, r.composite_bio_score);
    if (r.composite_bio_score != null) {
      scores.push(r.composite_bio_score);
    }
  }
  const minScore = scores.length ? Math.min(...scores) : null;
  const maxScore = scores.length ? Math.max(...scores) : null;

  if (minScore == null || maxScore == null) {
    legendLowEl.textContent = "Low: N/A";
    legendHighEl.textContent = "High: N/A";
    legendNoteEl.textContent = "No data points in current filter.";
  } else if (maxScore === minScore) {
    legendLowEl.textContent = `Low = High: ${minScore.toFixed(1)}`;
    legendHighEl.textContent = "Same";
    legendNoteEl.textContent = "All visible scores are equal, so cells use a neutral color.";
  } else {
    legendLowEl.textContent = `Low: ${minScore.toFixed(1)}`;
    legendHighEl.textContent = `High: ${maxScore.toFixed(1)}`;
    legendNoteEl.textContent = "Colors are relative to the current filter (branch/agent view).";
  }

  // Corner cell (top-left)
  const corner = document.createElement("div");
  corner.className = "axis axis-corner";
  corner.title = "Y-axis: Days of Week, X-axis: Hours of Day";
  heatmapEl.appendChild(corner);

  // X-axis header: hours 0-23
  for (let hour = 0; hour < 24; hour += 1) {
    const h = document.createElement("div");
    h.className = "axis axis-x";
    h.textContent = String(hour);
    h.title = `Hour ${hour}`;
    heatmapEl.appendChild(h);
  }

  for (let day = 0; day < 7; day += 1) {
    // Y-axis label for this day row
    const dayLabel = document.createElement("div");
    dayLabel.className = "axis axis-y";
    dayLabel.textContent = DAY_LABELS[day] ?? `Day ${day}`;
    dayLabel.title = `Day of week ${day}`;
    heatmapEl.appendChild(dayLabel);

    for (let hour = 0; hour < 24; hour += 1) {
      const key = `${day}-${hour}`;
      const score = map.get(key);
      const cell = document.createElement("div");
      cell.className = "cell";
      cell.style.background = scoreToColor(score, minScore, maxScore);
      cell.title = `${DAY_LABELS[day] ?? day} @ ${hour}:00 — Score: ${score ?? "N/A"}`;
      heatmapEl.appendChild(cell);
    }
  }
}

async function loadHeatmap() {
  const branch = branchInput.value.trim();
  const agent = agentSelect.value;
  const params = new URLSearchParams({ branch_id: branch });
  if (agent) params.set("agent_id", agent);
  const res = await fetch(`/api/heatmap?${params.toString()}`);
  const payload = await res.json();
  const rows = Array.isArray(payload) ? payload : (payload.rows ?? []);
  renderHeatmap(rows);

  if (payload?.source === "branch_average_fallback" && agent) {
    legendNoteEl.textContent = `Cold start fallback active for ${agent}: showing branch-average heatmap until 10 module completions.`;
  }
}

async function loadInsight() {
  const agent = agentSelect.value;
  if (!agent) {
    insightText.textContent = "Please choose an agent.";
    return;
  }
  const res = await fetch(`/api/insight?agent_id=${encodeURIComponent(agent)}`);
  const data = await res.json();
  insightText.textContent = data.message;
}

async function refreshAll() {
  await loadAgents();
  await loadHeatmap();
  await loadInsight();
}

reloadBtn.addEventListener("click", refreshAll);
agentSelect.addEventListener("change", async () => {
  await loadHeatmap();
  await loadInsight();
});
branchInput.addEventListener("change", refreshAll);

recomputeBtn.addEventListener("click", async () => {
  await fetch("/api/recompute", { method: "POST" });
  await refreshAll();
});

refreshAll();

