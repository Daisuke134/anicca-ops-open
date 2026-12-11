"""Lint marketing copy for link problems.

ct-coded install links are validated against the one canonical contract in
`ct_contract.py`, so the authoring gate and the live `/go` redirect handler agree
on exactly which `ct` values reach the App Store. See ct_contract.py for why a
divergent rule fragments attribution.
"""

import os
import re
import sys
from urllib.parse import parse_qs, urlparse

_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from ct_contract import lint_problem

URL_RE = re.compile(r"https?://[^\s<>\"')\]]+")
APP_STORE_HOSTS = {"apps.apple.com", "itunes.apple.com"}


def _problems_for_url(url: str) -> list[str]:
    parsed = urlparse(url)
    host = parsed.netloc.lower().split(":", 1)[0]
    if host in APP_STORE_HOSTS:
        return ["direct-app-store"]
    if host == "aniccaai.com" and parsed.path.startswith("/go/"):
        ct_values = parse_qs(parsed.query).get("ct", [])
        problem = lint_problem(ct_values[0] if ct_values else "")
        return [problem] if problem else []
    return []


def lint(text: str) -> list[str]:
    problems: list[str] = []
    for match in URL_RE.finditer(text):
        problems.extend(_problems_for_url(match.group(0)))
    return problems


def main(argv: list[str]) -> int:
    text = argv[1] if len(argv) > 1 else ""
    problems = lint(text)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
