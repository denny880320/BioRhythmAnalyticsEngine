CREATE TABLE IF NOT EXISTS AgentProfiles (
    agent_id TEXT PRIMARY KEY,
    branch_id TEXT NOT NULL,
    calculated_peak_hour INTEGER,
    calculated_peak_day INTEGER,
    total_modules_completed INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ModuleDifficultyBaseline (
    module_id TEXT PRIMARY KEY,
    average_completion_time REAL NOT NULL,
    average_pass_rate REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS HourlyBioAggregates (
    aggregate_id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    day_of_week INTEGER NOT NULL CHECK(day_of_week BETWEEN 0 AND 6),
    hour_of_day INTEGER NOT NULL CHECK(hour_of_day BETWEEN 0 AND 23),
    composite_bio_score REAL NOT NULL,
    data_points_count INTEGER NOT NULL DEFAULT 0,
    UNIQUE(agent_id, day_of_week, hour_of_day),
    FOREIGN KEY(agent_id) REFERENCES AgentProfiles(agent_id)
);

CREATE TABLE IF NOT EXISTS QuizAttempts (
    attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    module_id TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    accuracy REAL NOT NULL CHECK(accuracy BETWEEN 0 AND 1),
    tab_switches INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS SprintSessions (
    session_id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    module_id TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    completion_seconds INTEGER NOT NULL,
    interactions_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS RecallQueue (
    recall_id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id TEXT NOT NULL,
    module_id TEXT NOT NULL,
    due_at TEXT NOT NULL,
    stage INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    UNIQUE(agent_id, module_id, stage)
);

