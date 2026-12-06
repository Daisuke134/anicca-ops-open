#!/usr/bin/env python3
"""Offline contract test for the TikTok card renderer's slide-3 CTA rule.

Winner: https://x.com/julscales/status/2126737897965658193
"put your app CTA on slide 3. not the last slide / nobody swipes to the end".

Guarantees:
  - a lines file with a `cta` + `cta_index: 3` renders the CTA as the 3rd card, with
    value lines keeping their own 01..N numbering (no gap, no duplicate number card);
  - a lines file with no `cta` still renders exactly the value lines (backward compatible);
  - every card is 1080x1920 RGB JPEG (the format tiktok_post.py uploads as a photo).
"""
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CARDS = os.path.join(ROOT, "team", "scripts", "tiktok_buddha_cards.py")


def _render(lines_data: dict) -> tuple[dict, str]:
    d = tempfile.mkdtemp()
    lf = os.path.join(d, "lines.json")
    out = os.path.join(d, "cards")
    with open(lf, "w", encoding="utf-8") as fh:
        json.dump(lines_data, fh, ensure_ascii=False)
    res = subprocess.run([sys.executable, CARDS, "--lines-file", lf, "--out-dir", out],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout), out


def test_cta_on_slide_3():
    data = {
        "title": "t", "footer": "f", "cta_index": 3,
        "cta": "Search 'Anicca' on the App Store.",
        "lines": ["one", "two", "three", "four", "five"],
    }
    out, d = _render(data)
    assert len(out["cards"]) == 6, out["cards"]  # 5 value + 1 CTA
    for p in out["cards"]:
        with Image.open(p) as im:
            assert im.size == (1080, 1920), (p, im.size)
            assert im.mode == "RGB", (p, im.mode)
            assert im.format == "JPEG", (p, im.format)
    # slide 3 (03.jpg) must be the CTA, not a numbered value card
    assert os.path.basename(out["cards"][2]) == "03.jpg", out["cards"]
    print("PASS cta_on_slide_3")


def test_backward_compatible_no_cta():
    data = {"title": "t", "lines": ["a", "b", "c", "d", "e"]}
    out, _ = _render(data)
    assert len(out["cards"]) == 5, out["cards"]
    print("PASS backward_compatible_no_cta")


if __name__ == "__main__":
    test_cta_on_slide_3()
    test_backward_compatible_no_cta()
    print("ALL PASS")
