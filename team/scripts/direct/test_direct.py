"""Smoke tests for the free direct posting scripts (no network)."""
import importlib.util, json, os, py_compile
HERE = os.path.dirname(os.path.abspath(__file__))

def test_compile_all():
    for f in os.listdir(HERE):
        if f.endswith(".py"):
            py_compile.compile(os.path.join(HERE, f), doraise=True)

def test_queue_valid():
    q = json.load(open(os.path.join(HERE, "..", "..", "distribution", "direct-queue.json")))
    for i in q["items"]:
        assert i["source_url"].startswith("https://")
        assert i["status"] in ("queued", "posted", "failed", "skipped_stale")


def test_valid_url_rejects_none_string():
    spec = importlib.util.spec_from_file_location("slot_runner", os.path.join(HERE, "slot_runner.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.valid_url("None") is None
    assert m.valid_url(None) is None
    assert m.valid_url("http://youtube.com/shorts/abc") is None
    assert m.valid_url("https://youtube.com/shorts/3kYxz895Y1U") == "https://youtube.com/shorts/3kYxz895Y1U"


def test_posted_items_have_real_url():
    q = json.load(open(os.path.join(HERE, "..", "..", "distribution", "direct-queue.json")))
    for i in q["items"]:
        if i["status"] == "posted":
            assert str(i.get("url", "")).startswith("https://"), i["id"]
