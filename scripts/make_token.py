"""Make an API token and the matching auth entry for the server.

    python scripts/make_token.py analyst
    python scripts/make_token.py manager south

Prints the token (give it to the client; it is shown once and never stored) and the entry to add to
T2S_AUTH_TOKENS (comma-separated) or to the file named by T2S_AUTH_TOKENS_FILE. See app/api/auth.py.
"""
from __future__ import annotations

import secrets
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.api.auth import REGIONS, ROLES, hash_token  # noqa: E402


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ROLES or len(argv) > 2:
        print(f"usage: make_token.py <{'|'.join(ROLES)}> [region]", file=sys.stderr)
        return 2
    role, region = argv[0], (argv[1] if len(argv) == 2 else None)
    if role == "manager" and region not in REGIONS:
        print(f"a manager token needs a region: {', '.join(REGIONS)}", file=sys.stderr)
        return 2
    if role != "manager" and region:
        print("only manager tokens carry a region", file=sys.stderr)
        return 2
    token = secrets.token_urlsafe(32)
    entry = f"{hash_token(token)}:{role}" + (f":{region}" if region else "")
    print(f"token (give to the client, not stored): {token}")
    print(f"server entry (T2S_AUTH_TOKENS):          {entry}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
