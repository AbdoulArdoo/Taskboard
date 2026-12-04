
## Validation rules
Invalid input is rejected with **422 Unprocessable Entity** (FastAPI's standard validation response).

| Field | Rule | Response if violated |
| --- | --- | --- |
| `title` | Required on create, trimmed, 1–200 characters, never `null` | 422 |
| `description` | Optional, at most 2,000 characters | 422 |
| `status` | One of `todo`, `in_progress`, `done`; default `todo`; never `null` | 422 |
| Unknown fields (e.g. `id`, `owner`) | Rejected: a client cannot set server-side fields | 422 |
| `task_id` (path) | Positive integer | 422 if not, 404 if unknown |