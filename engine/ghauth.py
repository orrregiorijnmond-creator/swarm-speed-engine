"""GHAUTH — GitHub-API-headers. Token: env LB_GH_PAT eerst, anders .secrets.env."""
import os
from pathlib import Path

PAT = os.environ.get("LB_GH_PAT") or None
if not PAT:
    _p = Path(__file__).resolve().parent / ".secrets.env"
    if _p.exists():
        for _l in _p.read_text(encoding="utf-8", errors="replace").splitlines():
            if _l.startswith("LB_GH_PAT="):
                _v = _l.strip().split("=", 1)[1].strip()
                if _v:
                    PAT = _v
                break


def headers(extra=None):
    h = {"User-Agent": "swarm-research", "Accept": "application/vnd.github+json"}
    if extra:
        h.update(extra)
    if PAT:
        h["Authorization"] = "Bearer " + PAT
    return h


def heeft_token():
    return PAT is not None
