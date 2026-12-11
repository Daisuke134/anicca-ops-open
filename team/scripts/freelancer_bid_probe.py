#!/usr/bin/env python3
"""Read-only Freelancer.com free-tier bid balance from the box CDP browser.

Why: the revenue loop keeps firing "send proposals to every fitting fixed-price
job" sweeps while the account is at 0 of 6 free bids, and each wasted fire reached
rc=124. This prints one line and exits 1 when no free bids remain, so the loop can
skip the send step instead of re-discovering it by browsing.

Reads a logged-in page over Chrome DevTools Protocol. Never prints cookies.
Exit: 0 = free bids available, 1 = out of free bids / not logged in, 2 = CDP unreachable.
"""
import argparse
import json
import re
import sys
import urllib.request


def _list_pages(port):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=10) as r:
        return json.load(r)


class Tab:
    def __init__(self, port):
        import websocket

        pages = [t for t in _list_pages(port) if t.get("type") == "page"]
        if not pages:
            raise RuntimeError("no page tab")
        self.ws = websocket.create_connection(pages[0]["webSocketDebuggerUrl"], timeout=30, max_size=None)
        self._id = 0

    def _send(self, method, params=None):
        self._id += 1
        mid = self._id
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == mid:
                return msg

    def goto(self, url, wait=5):
        import time

        self._send("Page.enable")
        self._send("Page.navigate", {"url": url})
        time.sleep(wait)

    def text(self):
        r = self._send("Runtime.evaluate", {
            "expression": "document.body.innerText",
            "returnByValue": True,
        })
        return r["result"]["result"].get("value", "")

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


PROBE_URL = "https://www.freelancer.com/projects/blog-writing/flipkart-meesho-fashion-promotion"


def parse_balance(text):
    m = re.search(r"(\d+)\s+bids?\s+left\s+out\s+of\s+(\d+)", text)
    if m:
        return int(m.group(1)), int(m.group(2))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=9240)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        assert parse_balance("0 bids left out of 6") == (0, 6)
        assert parse_balance("3 bids left out of 6") == (3, 6)
        assert parse_balance("no bids here") is None
        print("RESULT selftest=pass")
        return 0

    try:
        t = Tab(args.port)
    except Exception as e:
        print(f"RESULT cdp=unreachable err={type(e).__name__} port={args.port}")
        return 2
    try:
        t.goto(PROBE_URL, wait=5)
        text = t.text()
    finally:
        t.close()

    if "log in" in text.lower() and "bids left" not in text:
        print("RESULT login=required")
        return 1
    bal = parse_balance(text)
    if bal is None:
        print("RESULT balance=unmeasured (expected 'N bids left out of M')")
        return 2
    left, total = bal
    print(f"RESULT bids_left={left} bids_total={total} available={'yes' if left > 0 else 'no'}")
    return 0 if left > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
