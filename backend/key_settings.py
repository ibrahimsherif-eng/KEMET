"""Local-only AI provider key management for the presentation settings panel."""
import os
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from heritage_ai.common.config import ROOT
from heritage_ai.common.gemini import configured
from heritage_ai.common.provider_key import KEY_NAME, LEGACY_KEY_NAME

router = APIRouter(prefix="/api/settings")
ENV_FILE = ROOT / ".env"


class KeyInput(BaseModel):
    key: str = Field(min_length=8, max_length=512)


def require_local_page(request: Request):
    origin = request.headers.get("origin", "")
    allowed = {f"http://{host}:{port}" for host in ("127.0.0.1", "localhost")
               for port in (5173, 8000, 8001, 8002)}
    if origin not in allowed:
        raise HTTPException(403, "Open Kemet locally to change its API key.")


def write_key(value: str):
    original = ENV_FILE.read_text(encoding="utf-8") if ENV_FILE.exists() else ""
    lines = [line for line in original.splitlines()
             if not re.match(rf"^\s*(?:export\s+)?(?:{KEY_NAME}|{LEGACY_KEY_NAME})\s*=", line)]
    lines.append(f"{KEY_NAME}={value}")
    temporary = Path(str(ENV_FILE) + ".tmp")
    try:
        temporary.write_text("\n".join(lines) + "\n", encoding="utf-8")
        os.replace(temporary, ENV_FILE)
    finally:
        temporary.unlink(missing_ok=True)
    os.environ[KEY_NAME] = value
    os.environ.pop(LEGACY_KEY_NAME, None)


@router.get("/gemini", include_in_schema=False)
@router.get("/ai-key")
def key_status():
    return {"configured": configured()}


@router.put("/gemini", include_in_schema=False)
@router.put("/ai-key")
def save_key(body: KeyInput, request: Request):
    require_local_page(request)
    key = body.key.strip()
    if not re.fullmatch(r"[A-Za-z0-9._~+/-]+", key):
        raise HTTPException(422, "Enter a valid API key without spaces.")
    try:
        write_key(key)
    except OSError:
        raise HTTPException(500, "Could not save the API key locally.") from None
    return {"configured": True}


@router.delete("/gemini", include_in_schema=False)
@router.delete("/ai-key")
def clear_key(request: Request):
    require_local_page(request)
    try:
        write_key("")
    except OSError:
        raise HTTPException(500, "Could not clear the API key locally.") from None
    return {"configured": False}
