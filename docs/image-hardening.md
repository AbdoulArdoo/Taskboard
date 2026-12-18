# Image hardening

Session 5 lab: TaskBoard packaged in a container image, measured before and after hardening.

| Measure | Naive image | Hardened image |
|---|---|---|
| Image size | 2.3 GB on disk (567 MB content size) | |
| User running the API | root (`uid=0(root) gid=0(root)`) | |
| Files copied that should not be there | `.git/`, `.venv/`, `.github/`, `.coverage`, `.pytest_cache/`, `.ruff_cache/`, `reports/`, `tests/`, `docs/`, `Dockerfile`, `.gitleaks.toml`, `.gitleaksignore`, `.gitignore` | |
| Secret visible with docker inspect or history | Yes: `TASKBOARD_API_KEY=dev-key-not-for-prod` in both | |
| HIGH + CRITICAL vulnerabilities (Trivy) | _Step 3_ | |
| Of which with a fix available | _Step 3_ | |
| Hadolint warnings | _Step 2_ | |
| Trivy config findings (HIGH, CRITICAL) | _Step 2_ | |

## Step 1 · Questions on the naive image

**1. Which files from the laptop ended up in `/app`, and why is each one a problem?**
`COPY . .` copied the whole project folder:
- **`.git/`**: the full Git history, including every deleted file and the fake admin token of session 4 (commit `e5e9297`). Anyone who pulls the image can run `git log -p` and read it.
- **`.venv/`**: a virtual environment built on macOS, useless and possibly broken on Linux. It adds size and a second, unscanned copy of every dependency.
- **`.coverage`, `.pytest_cache/`, `.ruff_cache/`, `reports/`**: local test and lint artefacts. They are useless in production and can reveal file paths and internal details.
- **`tests/`, `docs/`, `.github/`, `Dockerfile`, `.gitleaks*`**: not needed to run the API. They give an attacker a map of the application, of the CI pipeline and of our security decisions.
- **`.env`**: not present on this laptop, but nothing would have stopped it. A developer's real `.env` would have shipped inside the image with every real secret in it.

**2. Which command proves that the API key can be read without running the container?**
`docker inspect taskboard:naive --format '{{json .Config.Env}}'` prints `TASKBOARD_API_KEY=dev-key-not-for-prod`, and `docker history --no-trunc taskboard:naive` shows the `ENV TASKBOARD_API_KEY=...` layer. Both only need the image, not a running container. In session 4, gitleaks found the admin token in the Git history although we had deleted it from the code: a secret that was published once must be considered known, revoked and replaced. Removing the `ENV` line from a later version of the image does not remove it from images that were already pulled.

**3. What can an attacker do as root that an unprivileged user could not?**
With a remote code execution bug such as the `/debug/calc` `eval` of session 4, the attacker runs code with the rights of the API process. As root inside the container they can install tools (`apt-get install`), modify or replace any file, including the application code, read every file in the image (including `.git` and the key), and change the system configuration. Root also makes a container escape much more dangerous: a kernel or runtime vulnerability, or a badly configured container (privileged, mounted Docker socket), turns root in the container into root on the host. An unprivileged user could only read and write the few files it owns.
