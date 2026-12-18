# Scan triage

Findings from the scans of the `feature/debug-tools` pull request (session 4).
Tools: Bandit (SAST), pip-audit (SCA), gitleaks (secrets).

| ID | Tool | Rule | Location | Severity / confidence | Decision | Reason | Fixed in |
|----|------|------|----------|-----------------------|----------|--------|----------|
| F1 | Bandit | B602 | app/routers/debug.py:15 | High / High | Fix (eliminate) | `host` goes straight into a shell: `/debug/ping?host=example.com;cat /etc/passwd` runs `cat /etc/passwd` on the server, so anyone on the Internet can run any command (remote code execution). Passing a list of arguments without `shell=True` would stop the injection, but a public API has no reason to run commands on its server at all, so the `/debug/ping` endpoint is removed. | fix(security) commit, PR feature/debug-tools |
| F2 | Bandit | B307 | app/routers/debug.py:22 | Medium / High | Fix (eliminate) | `eval(expression)` runs any Python an attacker sends, e.g. `__import__('os').system('id')`: remote code execution again. A calculator is not a TaskBoard feature, so `/debug/calc` is removed. | fix(security) commit |
| F3 | Bandit | B324 | app/routers/debug.py:28 | High / High | False positive (expressed in code) | MD5 is only used as a cache key (ETag) for public text, not to protect a password or a signature. Made explicit with `hashlib.md5(..., usedforsecurity=False)`, which Bandit accepts; no `# nosec` needed. The `/debug` router now also requires the API key (SR-1). | fix(security) commit |
| F4 | Bandit | B105 | app/routers/debug.py:9 | Low / Medium | Fix (eliminate) | A secret written in the code is readable by anyone who can read the repository. It should live in an environment variable, like `TASKBOARD_API_KEY` in session 3. On top of that, a public endpoint that tells anyone whether a guessed token is the admin one is an oracle for brute force, so `/debug/admin` and `ADMIN_TOKEN` are removed. | fix(security) commit |
| F5 | Bandit | B404 | app/routers/debug.py:3 | Low / High | Fix (gone with F1) | Only a warning to be careful with `subprocess`. It disappears because `/debug/ping` was removed and `subprocess` is no longer imported. | fix(security) commit |
| F6 | pip-audit | PYSEC-2026-1473 (CVE-2024-22195), PYSEC-2026-1474 (CVE-2024-34064), PYSEC-2026-1472 (CVE-2024-56201), PYSEC-2026-1475 (CVE-2024-56326), PYSEC-2026-1471 (CVE-2025-27516) | requirements.txt: jinja2==3.1.2 | XSS via `xmlattr`, and sandbox escape / code execution for whoever controls a template | Fix (eliminate) | `grep -rn jinja2 app/` finds nothing: the package is not used anywhere, so it is pure risk. Removed from `requirements.txt` instead of upgraded to 3.1.6; it will come back, at a fixed version, when the HTML export is really built. | fix(deps) commit |
| F7 | gitleaks | taskboard-admin-token (custom rule) | app/routers/debug.py:9, commit of "feat: add debug endpoints" | Secret in Git history | Accept (fake secret) | Fake token from the lab, never valid; a real one would have been revoked and replaced first. Recorded with one fingerprint in `.gitleaksignore`. | chore(security) commit |

## Answers to the lab questions

**B101 (assert):** Python removes `assert` statements when run with `-O`, so an `assert` used as a security check in application code can silently disappear in production; in pytest, `assert` is exactly how a test states what must be true and tests are never run with `-O`, so it is normal there.

**B105 and the `-ll` threshold:** No. B105 is reported with low severity, so `bandit -r app -ll -ii` (medium or higher) would have let the hardcoded token through. A secret scanner (gitleaks, and GitHub secret scanning for known providers) is better placed to catch it, because it looks for secrets in every file and in the whole Git history.

**One pip-audit vulnerability, looked up on osv.dev:** CVE-2025-27516 (GHSA-cpwx-vrp4-4pq7, fixed in Jinja 3.1.6). An attacker who controls the content of a template can escape Jinja's sandbox through the `|attr` filter and run arbitrary Python code on the server. TaskBoard would only be exposed if it rendered templates written or influenced by users (for example a user-defined HTML export template); with Jinja installed but never imported, it is not exploitable today, which is why removing the unused package is the cleanest fix.

### Secrets (Step 4)

**What gitleaks reported at first:** nothing. With the default rules, gitleaks 8.30 did not report `tb_admin_7f3K9qLm2xV8nR4wP1zY6sD0`: its `generic-api-key` rule ignores values containing common words such as `admin`, to reduce false positives. Bandit had flagged it (B105) but gitleaks had not. We added a custom rule for our own token format in `.gitleaks.toml` (`tb_admin_` followed by 16+ characters, on top of the default rules); after that the history scan found it. Because this triage file quotes the fake token to explain the finding, `.gitleaks.toml` allowlists `docs/scan-triage.md` for this one rule only; every other file and every default rule stay active.

1. **Why does the history scan find the token while the files scan does not?** The files scan only reads the files as they are now, and the token was deleted from `debug.py`. The history scan reads every commit, and the commit "feat: add debug endpoints for the support team" still contains the line with the token.
2. **Who can read that commit today?** Everyone who can see the repository: both of us, the instructor, anyone with a clone or a fork made after the push, and anyone at all if the repository is public. Their copies keep the commit even if we change our history.
3. **Why is deleting the line, or rewriting history, not enough for a real token?** Once pushed, the secret must be treated as known by attackers: copies already exist in clones, forks, CI logs and caches that we cannot clean. The token itself must be revoked (made invalid) and replaced with a new one stored outside the code, for example in an environment variable or the repository's secrets store; cleaning the history is only a tidy-up afterwards.

**Fake test key:** `test-key-not-a-secret` in `tests/conftest.py` and `change-me` in `.env.example` are not reported by gitleaks; both are placeholders on purpose (session 3).

**Would GitHub secret scanning have recognised `tb_admin_...`?** No. GitHub recognises the formats of known providers (AWS, Stripe, GitHub tokens...), not a format we invented, and default gitleaks rules did not catch it either. One tool alone misses things: we combine several (Bandit B105, gitleaks with a custom rule, GitHub push protection) and keep secrets out of the code in the first place.

## Bonus 3: CodeQL compared with Bandit

We enabled CodeQL default setup (Settings → Advanced Security). Its first analysis ran on `main`, after the debug router was fixed, and reported **0 code scanning alerts**, like Bandit and Semgrep on the same code.
CodeQL works differently from Bandit: instead of matching dangerous patterns line by line, it follows the data flow from a user input (a query parameter such as `host`) to a dangerous sink (`subprocess.run`, `eval`), so it would report the injection itself rather than the mere use of `shell=True`. Its limit here is that it only analyses the default branch and pull requests, so it could not be compared on the vulnerable commit `e5e9297`; it will now also run on every new pull request and catch the next risky change.

## Limits

- **Which threats from session 3 did the scanners find?** Partly T4 (dependency tampering): pip-audit catches *known* vulnerable versions, which is one part of SR-4. They found nothing about T1, T2, T3 or T5, because those are about missing controls and design, not dangerous lines of code.
- **Which threats can they never find, and why?** T2 (a caller deleting another user's task) and T3 (no rate limit): the code is "correct" Python with no dangerous pattern; only the threat model, a review or a test that knows the business rule can say that an authorization check or a limit is missing. The same goes for T5 (HTTPS), which is a deployment setting.
- **Did a scanner find something the threat model had missed?** Yes: remote code execution through the debug endpoints (`shell=True`, `eval`) and a secret written in the code. Added to `docs/threat-model.md` as T14.
- **False positives:** 1 out of 7 findings (F3, MD5 used as a cache key), expressed in code rather than silenced. If gates were full of false positives, the team would learn to ignore them, add bare `# nosec` everywhere or disable the gate, and the real finding would slip through.
- **What would make us change the SAST thresholds (`-ll -ii`)?** Lowering them to `-l` (low severity) if a low-severity finding like B105 lets a real secret or a risky pattern through again, once the existing low findings are cleaned up; raising them only if medium findings turn out to be mostly false positives that block work for no reason.