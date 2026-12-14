"""Debug helpers for the support team."""
import hashlib
import subprocess

from fastapi import APIRouter

router = APIRouter(prefix="/debug", tags=["debug"])

ADMIN_TOKEN = "tb_admin_7f3K9qLm2xV8nR4wP1zY6sD0"


@router.get("/ping")
def ping(host: str) -> dict:
    """Check that a host is reachable from the server."""
    result = subprocess.run(f"ping -c 1 {host}", shell=True, check=False, capture_output=True, text=True)
    return {"returncode": result.returncode}


@router.get("/calc")
def calc(expression: str) -> dict:
    """Quick calculator for the support team."""
    return {"result": eval(expression)}


@router.get("/etag")
def etag(text: str) -> dict:
    """Cache key for a text, used by the front end."""
    return {"etag": hashlib.md5(text.encode()).hexdigest()}


@router.get("/admin")
def is_admin(token: str) -> dict:
    """Tell the support team whether a token is the admin token."""
    return {"admin": token == ADMIN_TOKEN}