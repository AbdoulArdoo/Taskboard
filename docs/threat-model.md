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

    client -->|F1 HTTPS JSON requests| api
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
| F1 | API client → TaskBoard API | HTTP requests (JSON bodies, headers) | Yes: Internet → runtime |
| F2 | TaskBoard API → API client | HTTP responses (tasks, error messages) | Yes: runtime → Internet |
| F3 | TaskBoard API ↔ Tasks DB | Tasks (create, read, update, delete) | No |
| F4 | TaskBoard API → Logs | Log lines (requests, errors) | No |
| F5 | Developer → GitHub repository | Source code, commits, pull requests | Yes: developer laptop → GitHub |
| F6 | GitHub repository → GitHub Actions runner | Code and workflow definition (`.github/workflows/ci.yml`) | No (both in the delivery chain) |
| F7 | GitHub Actions runner → TaskBoard API | Test results, built and deployed application | Yes: delivery chain → runtime |

Note: Tasks DB is currently an in-memory store inside the API process; it is drawn as a separate data store because it will become a real database.

## 2. Threats

_To be completed in Step 2._

## 3. Accepted risks

_To be completed in Step 2._
