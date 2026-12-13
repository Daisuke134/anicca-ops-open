#!/usr/bin/env python3
"""poster_creds.py: the one reader for a headless poster's credential (secret.py, field names only).

WHY THIS EXISTS
  `reddit_post.py`, `pinterest_post.py` and `facebook_post.py` each carried their own parse_kv /
  load_creds / missing_live trio. `samwise_garden.py` W2 flagged the third copy: one shared helper
  beats a new copy. This module holds that one copy, so a poster only binds its secret name and
  still never prints a credential value.

  Values are never returned for printing: `load_creds` parses the `secret.py get <name>` output into
  a dict, and `missing_live` answers with field NAMES only.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SECRET_PY = os.path.join(HERE, "secret.py")


def parse_kv(text: str) -> dict:
    """Parse the store's `key=value` block (or a JSON object) into a dict. Never logs values."""
    text = (text or "").strip()
    if not text:
        return {}
    if text.startswith("{"):
        try:
            d = json.loads(text)
            return {str(k): ("" if v is None else str(v)) for k, v in d.items()}
        except ValueError:
            return {}
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def load_creds(secret_name: str, secret_py: str = SECRET_PY, timeout: int = 90) -> dict:
    """Read a credential through secret.py. Returns present fields (values never printed)."""
    try:
        p = subprocess.run([sys.executable, secret_py, "get", secret_name],
                           capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return {}
    if p.returncode != 0:
        return {}
    return parse_kv(p.stdout)


def missing_live(creds: dict, required) -> list:
    """The `required` fields absent from the store (names only)."""
    return [f for f in required if not (creds.get(f) or "").strip()]
