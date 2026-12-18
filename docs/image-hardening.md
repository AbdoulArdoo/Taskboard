# Image hardening

Session 5 lab: TaskBoard packaged in a container image, measured before and after hardening.
| Hadolint warnings | 3 (DL3042, DL3064, DL3025) | 0 |
| Trivy config findings (HIGH, CRITICAL) | 2 (HIGH: DS-0002, CRITICAL: DS-0031) | 0 |
| Measure | Naive image | Hardened image |
|---|---|---|
| Image size | 2.3 GB on disk (567 MB content size) | |
| User running the API | root (`uid=0(root) gid=0(root)`) | |
| Files copied that should not be there | `.git/`, `.venv/`, `.github/`, `.coverage`, `.pytest_cache/`, `.ruff_cache/`, `reports/`, `tests/`, `docs/`, `Dockerfile`, `.gitleaks.toml`, `.gitleaksignore`, `.gitignore` | |
| Secret visible with docker inspect or history | Yes: `TASKBOARD_API_KEY=dev-key-not-for-prod` in both | |
| HIGH + CRITICAL vulnerabilities (Trivy) | 576: OS (Debian 13.8) 570 = 565 HIGH + 5 CRITICAL; Python packages 6 HIGH | |
| Of which with a fix available | 222: OS 216 = 215 HIGH + 1 CRITICAL; Python packages 6 HIGH | |
| Hadolint warnings | 3 (DL3042, DL3064, DL3025) | |
| Trivy config findings (HIGH, CRITICAL) | 2 (HIGH: DS-0002, CRITICAL: DS-0031) | |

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
## Findings

### Hadolint
- **DL3042** (line 4): `pip install` keeps its download cache inside the image, making it bigger for nothing. Fix in Step 4: `pip install --no-cache-dir`.
- **DL3064** (line 5): sensitive data in an `ENV` line. The API key becomes part of the image configuration. Fix in Step 4: remove the line; the key is given at runtime (`docker run -e`, a Kubernetes Secret in production).
- **DL3025** (line 7): `CMD` in shell form starts `/bin/sh`, which then starts uvicorn, so uvicorn does not receive Docker's stop signal and cannot shut down cleanly. Fix in Step 4: exec form `CMD ["uvicorn", ...]`.

### Trivy config
- **DS-0002** (HIGH): no `USER` instruction, so the API runs as root. A remote code execution gives the attacker root inside the container. Fix in Step 4: system user `taskboard` with UID 10001 and `USER 10001`.
- **DS-0031** (CRITICAL): possible exposure of the secret env `TASKBOARD_API_KEY`. Anyone who can pull the image can read it with `docker inspect`. Fix in Step 4: same as DL3064, no secret in the Dockerfile.
- **DS-0026** (LOW): no `HEALTHCHECK`, so Docker cannot tell whether the API still answers. Fix in Step 4: a `HEALTHCHECK` calling `/health` with Python's `urllib`.

### Question: did any tool flag the secret?
Yes, with our current versions both did: Hadolint 2.16 (DL3064) and Trivy (DS-0031, CRITICAL). But both only matched the variable **name** (`..._API_KEY`). They never looked at the value. The same key in `ENV TB_CFG=dev-key-not-for-prod` would pass both tools, and older versions of the tools did not have these rules at all. Scanners are a safety net that only finds what their rules describe. Secrets must be kept out by design (runtime injection, `.dockerignore`, code review), and the tools only confirm it.

## Step 3 · Scanning the naive image

Trivy 0.77 on `naive.tar` (`--severity HIGH,CRITICAL`): **576** findings, **222** of them with a fixed version (`--ignore-unfixed`).

| Target | HIGH + CRITICAL | With a fix |
|---|---|---|
| Operating system (Debian 13.8, 467 packages) | 570 (565 HIGH, 5 CRITICAL) | 216 (215 HIGH, 1 CRITICAL) |
| Python packages | 6 (6 HIGH) | 6 |
| **Total** | **576** | **222** |

**1. What share comes from the operating system, and what share from Python packages?**
Operating system: 570 / 576 = 0.990, so about **99 %**. Python packages: 6 / 576 = 0.010, so about **1 %**.
In session 4, pip-audit only covered the Python side, and only the packages listed in `requirements.txt`. It never saw the Debian packages. Note also that the 6 Python findings (`mcp`, `msgpack`...) do not come from TaskBoard's `requirements.txt` at all: they come from the laptop's `.venv/` (tools such as Semgrep installed for session 4) that `COPY . .` put into the image. Neither pip-audit nor our CI would ever have scanned them.

**2. One CRITICAL finding in an operating system package: is the package needed to run FastAPI?**
`openssh-client` (CVE-2026-60002, use-after-free, no fix yet). An SSH client is useless to a web API: the full `python:3.12` image ships it, together with compilers, `libxml2-dev` (CVE-2026-6653, CRITICAL) and kernel headers `linux-libc-dev` (CVE-2026-139281, CRITICAL), because it is a build environment. None of them is needed at runtime. The fix is not to patch them one by one, but to start from a smaller base image without them (`python:3.12-slim`, Step 4).

**3. Did Trivy find a secret in the image?**
No: the Secrets column is empty for every target. Yet the image contains the API key in its configuration (`ENV`, visible with `docker inspect`) and the old admin token in `.git/`. Trivy's image secret scanner reads the files of the image, not its configuration, and does not decompress Git objects. One more reason not to rely only on a scanner to keep secrets out.
## Step 4 · Hardening

**Why is `.env` in `.dockerignore` when it is already in `.gitignore`?**
`.gitignore` only tells Git what not to commit. `docker build` does not use Git: it sends the local folder (the build context) to the builder. A real `.env` on a developer's laptop is never in the repository but would still be sent to the build and copied by any `COPY . .`. `.dockerignore` is the only file that stops it.

**What does each runtime option prevent?**
- `--read-only`: the container's file system cannot be written. An attacker with code execution cannot drop tools or scripts, modify the application code, or persist anything.
- `--cap-drop ALL`: removes every Linux capability (for example `NET_RAW` for crafted packets, `CHOWN`, `SETUID`). Even a process running as root inside the container cannot use these kernel privileges.
- `--security-opt no-new-privileges`: a process can never gain more privileges than it started with, so setuid binaries (`su`, `passwd`...) cannot be used to become root.

**The API still works with a read-only file system. What does that tell us?**
The image is stateless: the API writes nothing to disk at runtime (no `.pyc` thanks to `PYTHONDONTWRITEBYTECODE`, logs go to stdout, tasks are kept in memory). It is ready for `readOnlyRootFilesystem: true` in Kubernetes (Step 5).

**Dev dependencies (bonus 3):** pytest, httpx, pytest-cov and ruff moved to `requirements-dev.txt`. The image installs only `requirements.txt` (fastapi, uvicorn); CI tests install `requirements-dev.txt`.