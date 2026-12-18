# TaskBoard threat model

## 1. Data flow diagram

```mermaid
flowchart LR
    subgraph internet [Internet, untrusted]
        client[API client]
    end

    subgraph runtime [TaskBoard runtime]
        api([TaskBoard API])
        db[(Tasks DB)]
        logs[(Logs)]
    end

    subgraph delivery [Delivery chain]
        dev[Developer]
        repo[(GitHub repository)]
        runner([GitHub Actions runner])
    end

    client -->|F1 HTTPS JSON requests + X-API-Key| api
    api -->|F2 HTTPS JSON responses| client
    api <-->|F3 tasks read/write| db
    api -->|F4 log lines| logs
    dev -->|F5 git push: code| repo
    repo -->|F6 code + workflow YAML| runner
    runner -->|F7 test results, deployment| api
```

### Data flows

| Flow | From → To | What moves | Crosses a boundary? |
|------|-----------|------------|---------------------|
| F1 | API client → TaskBoard API | HTTP requests (JSON bodies, headers incl. `X-API-Key`) | Yes: Internet → runtime |
| F2 | TaskBoard API → API client | HTTP responses (tasks, error messages) | Yes: runtime → Internet |
| F3 | TaskBoard API ↔ Tasks DB | Tasks (create, read, update, delete) | No |
| F4 | TaskBoard API → Logs | Log lines (requests, errors) | No |
| F5 | Developer → GitHub repository | Source code, commits, pull requests | Yes: developer laptop → GitHub |
| F6 | GitHub repository → GitHub Actions runner | Code and workflow definition (`.github/workflows/ci.yml`) | No (both in the delivery chain) |
| F7 | GitHub Actions runner → TaskBoard API | Test results, built and deployed application | Yes: delivery chain → runtime |

Note: Tasks DB is currently an in-memory store inside the API process; it is drawn as a separate data store because it will become a real database.

## 2. Threats

Scale: L (likelihood) and I (impact) from 1 to 3, Risk = L × I. Sorted by risk, highest first.

| ID | Element | STRIDE | Threat | L | I | Risk | Response |
|----|---------|--------|--------|---|---|------|----------|
| T1 | F1 API client → TaskBoard API | S | Anyone on the Internet can call every `/tasks` endpoint because there is no authentication, so they can read, change and delete all tasks. | 3 | 3 | 9 | Mitigate: SR-1 (API key, fail closed) — done |
| T2 | TaskBoard API | E | Any caller who has the API key can update or delete any task by changing the id in `/tasks/{id}` (broken object level authorization), so one user can wipe everyone's data. | 3 | 3 | 9 | Mitigate: SR-2 (task ownership) — planned |
| T3 | TaskBoard API / Tasks DB | D | An attacker sends thousands of `POST /tasks` requests; the in-memory store grows until the process runs out of memory and the API is down for everyone. | 3 | 3 | 9 | Mitigate: SR-3 (rate limit and store cap) — planned; payload size already capped (title 200, description 2 000 characters): a 100 000-character payload returns 422 (`test_huge_title_is_rejected`) |
| T14 | TaskBoard API (`/debug` router) | E | A debug endpoint added by a teammate passed user input to a shell (`/debug/ping`, `shell=True`) and to `eval` (`/debug/calc`), so anyone on the Internet could run commands and code on the server. Found by Bandit in session 4, missed by our threat model. | 3 | 3 | 9 | Eliminate: both endpoints removed, remaining `/debug` routes require the API key, and the Bandit gate in CI blocks this pattern (`docs/scan-triage.md`, F1 and F2) |
| T4 | GitHub repository → runner (F6) | T | `requirements.txt` has unpinned packages, so a malicious new release of a dependency is installed and executed by the next CI run and deployment. | 2 | 3 | 6 | Mitigate: SR-4 (pinned versions + `pip-audit`) — planned |
| T5 | F1 / F2 client ↔ API | I | If the API is reachable over plain HTTP, an attacker on the same network reads the `X-API-Key` header and the tasks in transit, then replays the key. | 2 | 3 | 6 | Mitigate: SR-5 (HTTPS only) — planned |
| T6 | Logs | R | A caller deletes tasks and nothing is recorded, so nobody can later prove which task was deleted, when, or by whom. | 2 | 2 | 4 | Mitigate: audit log line on every delete with task id and UTC time, never the API key (done, `test_delete_writes_audit_log`); *who* still needs user accounts (SR-2) |
| T7 | Tasks DB | D | The store is in memory: a crash or restart of the API process loses every task. | 2 | 2 | 4 | Accept (see section 3) |
| T8 | GitHub Actions runner | T | An attacker who takes over a third-party action moves its version tag to malicious code, which then runs in our pipeline with access to the repository. | 1 | 3 | 3 | Mitigate: every action pinned to a full commit SHA in `ci.yml` — done (session 2) |
| T9 | Developer → GitHub repository (F5) | S | An attacker who steals a developer's GitHub account pushes malicious code straight to `main`, which is then tested and deployed (F7). | 1 | 3 | 3 | Mitigate: ruleset on `main` (pull request + 4 required checks, no bypass) — done; 2FA on both accounts |
| T10 | GitHub Actions runner | I | A compromised step reads the `GITHUB_TOKEN` or the Git credentials left on the runner and uses them to push to the repository. | 1 | 3 | 3 | Mitigate: `permissions: contents: read` and `persist-credentials: false` in `ci.yml` — done (session 2) |
| T11 | Logs (F4) | I | If request headers are logged, the API key ends up in the log files, and anyone who can read the logs can call the API. | 1 | 3 | 3 | Mitigate: never log headers or the key (manual review of every logging change) |
| T12 | F2 TaskBoard API → API client | I | A malformed JSON body makes the API return an error that reveals internal details (stack trace, file paths, library versions) to the attacker. | 2 | 1 | 2 | Accept (see section 3). Finding (bonus 3): a malformed JSON body returns 422 `json_invalid` with the parser message ("Expecting property name enclosed in double quotes"), no stack trace, file path or key (`test_malformed_json_returns_safe_error`) |
| T13 | GitHub Actions runner | D | A test that hangs or a flood of pushes keeps runners busy for hours and blocks every other pull request. | 1 | 1 | 1 | Mitigate: `timeout-minutes` and `concurrency` with `cancel-in-progress` in `ci.yml` — done (session 2) |

Coverage: S (T1, T9), T (T4, T8), R (T6), I (T5, T10, T11, T12), D (T3, T7, T13), E (T2).
Delivery chain threats: T4, T8, T9, T10, T13.

## 3. Accepted risks

- **T7 (in-memory store, risk 4):** acceptable because TaskBoard only runs in development and tests; losing tasks on restart is expected. Revisit when the real database is introduced (`DATABASE_URL` in `.env.example`).
- **T12 (error details, risk 2):** acceptable because FastAPI returns a 422 with validation messages only, not a stack trace, and no debug mode is enabled. Checked in bonus task 3: a malformed JSON body only reveals the JSON parser message (it hints that the API is written in Python), no path, version or secret. Revisit at the deployment session, when production error handling is configured.

## 4. Review

- **Does the diagram still match the code on `main`?** Yes. Flow F1 was updated to show that every request now carries the `X-API-Key` header; `/health` stays public.
- **Every STRIDE letter and every element covered?** Yes: all six letters appear, and every element of the diagram (API client, API, Tasks DB, Logs, Developer, GitHub repository, runner) has at least one threat.
- **Every threat with risk ≥ 6 handled?** Yes: T1 is mitigated, T2–T5 are planned through SR-2 to SR-5. No risk ≥ 6 is accepted.
- **Is at least one mitigation verified by a test in CI?** Yes: SR-1 is verified by the 5 tests in `tests/test_auth.py`, which run on every pull request; a fail-open version turned the pipeline red (PR #9).
- **What would make us update this model?** (1) Adding user accounts and task ownership; (2) adding a real database or a deployment step to a cloud host.
- **Which threat did the partner find that the other had missed?** The delivery-chain threats on the runner (T8, T10): stolen tokens and moved action tags, which the API-focused first draft did not include.
