import argparse, io, contextlib, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import gemini_safe_commit as g

def test_pick_skips_items_without_task_id(tmp_path):
    inbox = tmp_path / "gemini.md"
    inbox.write_text("- [ ] @gemini please write something nice\n", encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        g.cmd_pick(argparse.Namespace(inbox=str(inbox)))
    assert "GEMINI-TASK" not in buf.getvalue()
