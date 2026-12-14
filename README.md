# TaskBoard v0.1

![CI](https://github.com/AbdoulArdoo/taskboard/actions/workflows/ci.yml/badge.svg)

## Purpose
TaskBoard is a small task-management REST API built with FastAPI for the ESIEE DevSecOps course. It exposes CRUD endpoints on tasks, stored in memory for now.

## Requirements
- Python 3.11 or newer
- Git

## Installation
```bash
git clone https://github.com/AbdoulArdoo/taskboard.git
cd taskboard
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run
```bash
uvicorn app.main:app --reload
```
Then open http://127.0.0.1:8000/docs (Swagger UI).

| Method | Path | Description |
| --- | --- | --- |
| GET | /health | Health check |
| POST | /tasks | Create a task (201) |
| GET | /tasks | List tasks |
| GET | /tasks/{task_id} | Get one task (404 if unknown) |
| PATCH | /tasks/{task_id} | Update only the fields sent (404 if unknown) |
| DELETE | /tasks/{task_id} | Delete a task (204, 404 if unknown) |

## Tests
```bash
pytest -v
```

## Environment variables
Copy `.env.example` to `.env` and adjust the values locally:
```bash
cp .env.example .env
```
**Never commit `.env`.** It is ignored by `.gitignore`; only `.env.example` (placeholder values) is versioned.

Every request to `/tasks` must carry the header `X-API-Key` with the value of `TASKBOARD_API_KEY`; without a configured key the API answers 503 (fail closed). `/health` stays public.

## Project structure
```
taskboard/
├── app/
│   ├── main.py          # FastAPI app + /health
│   ├── schemas.py       # Pydantic models (validation)
│   └── routers/
│       └── tasks.py     # /tasks CRUD endpoints
├── tests/
│   ├── conftest.py      # fixtures: empty store + test client
│   └── test_tasks.py    # 16 tests (success + failure)
├── docs/
├── .gitignore
├── .env.example
├── README.md
└── requirements.txt
```