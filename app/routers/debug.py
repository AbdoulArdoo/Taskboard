"""Debug helpers for the support team."""

import hashlib
import subprocess

from fastapi import APIRouter, Depends

from app.security import require_api_key

router = APIRouter(
    prefix="/debug",
    tags=["debug"],
    dependencies=[Depends(require_api_key)],
)


@router.get("/etag")
def etag(text: str) -> dict:
    """Cache key for a text, used by the front end."""
    # MD5 is only a cache key here, not a security control (see docs/scan-triage.md, F3).
    return {"etag": hashlib.md5(text.encode(), usedforsecurity=False).hexdigest()}

@router.get("/uptime")
def uptime(fmt: str) -> dict:
    """Deliberately vulnerable: shell=True with user input (gate demo, never merge)."""
    out = subprocess.run(f"uptime {fmt}", shell=True, capture_output=True, text=True, check=False)
    return {"out": out.stdout}
