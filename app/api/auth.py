"""Bearer-token authentication for the HTTP API.

Without it, `role` and `region` in a request body are caller-asserted. With it, the server decides
who the caller is: a bearer token maps to exactly one (role, region) and the request may not claim
anything else.

Configuration (environment, read on every request so tests and operators can change it):

    T2S_AUTH_TOKENS   comma-separated entries  <sha256-hex>:<role>[:<region>]
                      e.g.  3f1c...:analyst,9ab0...:manager:south,77de...:admin
    T2S_AUTH_TOKENS_FILE   alternative: path to a file with one such entry per line (# comments ok)

Only SHA-256 digests are stored, never the tokens. Generate a token and its entry with
`python scripts/make_token.py <role> [region]`. Tokens should be long random strings (the script
makes 256-bit ones), so an unsalted digest is adequate here; this is an API credential, not a
human password.

If neither variable yields an entry, auth is DISABLED and the API behaves as before (caller-asserted
roles, demo mode). If entries exist, auth is REQUIRED on /query and /audit; a malformed entry
makes the API refuse every authenticated request rather than silently run open.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, Request

ROLES = ("analyst", "manager", "admin")
REGIONS = ("north", "south", "east", "west")


@dataclass(frozen=True)
class Principal:
    role: str
    region: str | None


class AuthConfigError(RuntimeError):
    pass


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _parse(entries: list[str]) -> dict[str, Principal]:
    out: dict[str, Principal] = {}
    for raw in entries:
        entry = raw.strip()
        if not entry or entry.startswith("#"):
            continue
        parts = entry.split(":")
        if len(parts) not in (2, 3):
            raise AuthConfigError("auth entry must be <sha256-hex>:<role>[:<region>]")
        digest, role = parts[0].lower(), parts[1]
        region = parts[2] if len(parts) == 3 else None
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise AuthConfigError("auth entry digest must be 64 hex characters")
        if role not in ROLES:
            raise AuthConfigError(f"auth entry has unknown role {role!r}")
        if role == "manager" and region not in REGIONS:
            raise AuthConfigError("a manager entry needs a region (north, south, east or west)")
        if role != "manager" and region is not None:
            raise AuthConfigError("only manager entries carry a region")
        out[digest] = Principal(role, region)
    return out


def load_principals() -> dict[str, Principal]:
    """Digest -> principal from the environment. Empty means auth is disabled."""
    entries: list[str] = []
    inline = os.environ.get("T2S_AUTH_TOKENS", "")
    if inline.strip():
        entries += inline.split(",")
    path = os.environ.get("T2S_AUTH_TOKENS_FILE", "").strip()
    if path:
        entries += Path(path).read_text(encoding="utf-8").splitlines()
    return _parse(entries)


def auth_enabled() -> bool:
    try:
        return bool(load_principals())
    except (AuthConfigError, OSError):
        return True  # a broken auth config must fail closed, not turn auth off


def authenticate(request: Request) -> Principal | None:
    """None when auth is disabled; otherwise the verified Principal or an HTTP error."""
    try:
        principals = load_principals()
    except (AuthConfigError, OSError):
        raise HTTPException(status_code=503, detail="authentication is misconfigured; refusing requests") from None
    if not principals:
        return None
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise HTTPException(status_code=401, detail="missing bearer token", headers={"WWW-Authenticate": "Bearer"})
    digest = hash_token(token.strip())
    found: Principal | None = None
    for known, principal in principals.items():  # compare against every entry: no early exit on a match
        if hmac.compare_digest(known, digest):
            found = principal
    if found is None:
        raise HTTPException(status_code=401, detail="invalid token", headers={"WWW-Authenticate": "Bearer"})
    return found
