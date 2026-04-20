# Bio-Rhythm Analytics Engine (Python Web App)

This project follows the two requirement documents and is implemented as a web application using:

- Python (`Flask`)
- HTML + CSS + JavaScript
- SQLite relational database

## Implemented Features

- Manager heatmap dashboard (day-of-week x hour-of-day)
- Agent filter and branch filter
- Actionable insight panel
- Weighted Bio-Score algorithm (accuracy + speed + focus penalties)
- Batch aggregation worker writing to `HourlyBioAggregates`
- Cold start fallback (branch average until 10 completions)
- Forgetting-curve recall scheduling (spaced repetition)

## Main Files

- `app.py`: Flask web app and REST APIs
- `templates/index.html`: dashboard page
- `static/styles.css`: UI style
- `static/app.js`: dashboard logic
- `bio_rhythm_engine/schema.sql`: relational schema
- `bio_rhythm_engine/aggregation.py`: batch analytics
- `bio_rhythm_engine/service.py`: heatmap and insight services

## Run Locally

```bash
python3 -m pip install -r requirements.txt
python3 app.py
```

Open:

- `http://127.0.0.1:5000`

## API Endpoints

- `GET /api/agents?branch_id=BR-TPE`
- `GET /api/heatmap?branch_id=BR-TPE&agent_id=A001`
- `GET /api/insight?agent_id=A001`
- `POST /api/recompute`

