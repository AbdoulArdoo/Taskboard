# TaskBoard security requirements

The 5 highest risks of `docs/threat-model.md`, turned into testable requirements.
References: OWASP Application Security Verification Standard (ASVS) 5.0.

## SR-1 · Every /tasks request is authenticated

- Threat: T1 (spoofing, risk 9)
- Requirement: The API rejects every request to `/tasks` that does not carry a valid API key in the `X-API-Key` header, with status 401 and the header `WWW-Authenticate: ApiKey`. If no key is configured on the server (`TASKBOARD_API_KEY` missing or empty), the API rejects every request to `/tasks` with status 503. The key is read from the environment, never written in the code. `GET /health` stays public and returns 200.
- ASVS 5.0: V6 Authentication
- Verified by: tests/test_auth.py (5 tests, run in CI on every pull request)
- Abuse story: As an anonymous attacker, I send `GET /tasks` without any key so that I can read every task. Expected result: 401, no data.

## SR-2 · A caller can only change or delete their own tasks

- Threat: T2 (elevation of privilege, risk 9)
- Requirement: Every task has an owner. A `PATCH` or `DELETE` on `/tasks/{id}` by a caller who is not the owner of that task returns 404 (not 403, so that the existence of the task is not revealed) and leaves the task unchanged.
- ASVS 5.0: V8 Authorization
- Verified by: not yet (planned when user accounts are added)
- Abuse story: As an authenticated user, I send `DELETE /tasks/1`, `DELETE /tasks/2`… so that I can erase other users' tasks. Expected result: 404 for every task I do not own, and those tasks still exist.

## SR-3 · Task creation is rate-limited and capped

- Threat: T3 (denial of service, risk 9)
- Requirement: A single API key can create at most 60 tasks per minute; above that, the API returns 429. The store holds at most 10 000 tasks; above that, `POST /tasks` returns 507 and existing tasks stay readable. Titles stay limited to 200 characters and descriptions to 2 000 (already enforced, 422 otherwise).
- ASVS 5.0: V2 Validation and Business Logic, V4 API and Web Service
- Verified by: not yet (planned for a later session); length limits already verified by `test_too_long_title_is_rejected`, `test_too_long_description_is_rejected`, `test_huge_title_is_rejected` and `test_huge_description_is_rejected` (100 000 characters, 422)
- Abuse story: As an attacker with a valid key, I send 100 000 `POST /tasks` requests in a loop so that the server runs out of memory and the API goes down for everyone. Expected result: 429 after the 60th request in a minute, and the API keeps answering `GET /health` with 200.

## SR-4 · Dependencies are pinned and audited

- Threat: T4 (tampering, risk 6)
- Requirement: Every package in `requirements.txt` is pinned to an exact version (`package==x.y.z`). The CI pipeline runs `pip-audit` on every pull request and fails if a dependency has a known vulnerability.
- ASVS 5.0: V15 Secure Coding and Architecture (dependencies), V13 Configuration
- Verified by: not yet (planned for a later session); then: the `pip-audit` CI check, required on `main`
- Abuse story: As a supply-chain attacker, I publish a malicious new release of a package TaskBoard depends on so that the next CI run and the next deployment install and execute my code. Expected result: the version is not installed because `requirements.txt` pins the previous one, and a known-vulnerable version makes the pipeline red.

## SR-5 · The API is only reachable over HTTPS

- Threat: T5 (information disclosure, risk 6)
- Requirement: In every deployed environment, the API is only reachable over HTTPS (TLS 1.2 or higher, terminated by the hosting platform). A plain HTTP request is either refused or redirected to HTTPS before it reaches the API, so the `X-API-Key` header never travels unencrypted.
- ASVS 5.0: V12 Secure Communication
- Verified by: manual review (planned for the deployment session)
- Abuse story: As an attacker on the same Wi-Fi as an API client, I capture the traffic to the API so that I can steal the API key and replay it. Expected result: the traffic is encrypted and the key is not readable.
