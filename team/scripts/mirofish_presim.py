#!/usr/bin/env python3
"""Run official MiroFish on the same 3 @diceai0 posts as the x_presim backtest.

Does not print secrets. Loads the Gemini key from /dev/shm/anicca-secrets/macmini-gemini
and the Zep key from /dev/shm/anicca-secrets/zep-mirofish (or env ZEP_API_KEY).
Writes one presim-log.csv row per post with backend=mirofish.

Usage:
  python3 team/scripts/mirofish_presim.py status
  python3 team/scripts/mirofish_presim.py backtest
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]  # anicca-ops-main
POSTS_PATH = ROOT / "team/metrics/mirofish-backtest-posts.json"
LOG_PATH = ROOT / "team/metrics/presim-log.csv"
MIROFISH_ROOT = Path(os.environ.get("MIROFISH_ROOT", "/workspace/MiroFish"))
PYTHON312 = Path(
    os.environ.get(
        "MIROFISH_PYTHON",
        "/home/box/.local/share/uv/python/cpython-3.12.16-linux-x86_64-gnu/bin/python3.12",
    )
)
BASE = os.environ.get("MIROFISH_API", "http://127.0.0.1:5001")
GEMINI_SECRET = Path("/dev/shm/anicca-secrets/macmini-gemini")
ZEP_SECRET = Path("/dev/shm/anicca-secrets/zep-mirofish")
GEMINI_DIRECT_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
# Default: local rotating proxy over all Gemini free-tier models (one model's
# free quota is only ~20 requests/day). Set MIROFISH_LLM_ROTATE=0 to go direct.
ROTATE = os.environ.get("MIROFISH_LLM_ROTATE", "1") != "0"
ROTATE_PORT = int(os.environ.get("ROTATE_PORT", "8787"))
LLM_BASE_URL = f"http://127.0.0.1:{ROTATE_PORT}/v1/" if ROTATE else GEMINI_DIRECT_URL
LLM_MODEL_NAME = os.environ.get("MIROFISH_MODEL", "gemini-2.5-flash-lite")
JST = ZoneInfo("Asia/Tokyo")

LOG_FIELDS = [
    "ts_jst",
    "surface",
    "account",
    "post_id",
    "text_sha",
    "backend",
    "baseline_impr",
    "stop_rate",
    "pred_impr",
    "pred_likes",
    "pred_replies",
    "pred_follows",
    "top_persona",
    "weak_persona",
    "fix_hint",
    "actual_impr",
    "actual_likes",
    "actual_replies",
    "actual_follows",
    "abs_log_err_impr",
    "abs_log_err_likes",
    "text_preview",
]


def _load_json_secret_field(path: Path, *fields: str) -> str | None:
    if not path.is_file():
        return None
    try:
        obj = json.loads(path.read_text())
    except Exception:
        return None
    if not isinstance(obj, dict):
        return None
    for f in fields:
        v = obj.get(f)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


def load_llm_key() -> str | None:
    return os.environ.get("LLM_API_KEY") or _load_json_secret_field(
        GEMINI_SECRET, "api_key", "token"
    )


def load_zep_key() -> str | None:
    return os.environ.get("ZEP_API_KEY") or _load_json_secret_field(
        ZEP_SECRET, "api_key", "token", "key"
    )


def zep_mode() -> str:
    """'cloud' if a Zep Cloud key exists and ZEP_BACKEND!=local, else 'local'.

    'local' = no-cloud shim on MiroFish branch local-zep-shim
    (backend/app/utils/local_zep.py): JSON graph store + Gemini extraction.
    """
    if os.environ.get("ZEP_BACKEND", "").lower() == "local":
        return "local"
    return "cloud" if load_zep_key() else "local"


def _shim_present() -> bool:
    return (MIROFISH_ROOT / "backend/app/utils/local_zep.py").is_file()


def status() -> int:
    llm = load_llm_key()
    zep = load_zep_key()
    backend_ok = (MIROFISH_ROOT / "backend" / ".venv").is_dir()
    py_ok = PYTHON312.is_file()
    print("MiroFish presim status")
    print(f"  install:   {'OK' if (MIROFISH_ROOT / 'backend').is_dir() else 'MISSING'} at {MIROFISH_ROOT}")
    print(f"  python3.12:{'OK' if py_ok else 'MISSING'}")
    print(f"  backend venv: {'OK' if backend_ok else 'MISSING'}")
    print(f"  LLM key:   {'present' if llm else 'MISSING'} (Gemini OpenAI-compat, model={LLM_MODEL_NAME})")
    mode = zep_mode()
    print(f"  graph memory: {mode}" + (" (Zep Cloud key present)" if mode == "cloud" else f" (no-cloud shim {'OK' if _shim_present() else 'MISSING — git -C /workspace/MiroFish checkout local-zep-shim'})"))
    print(f"  spend so far: ¥0 (no top-up placed)")
    print(f"  default simulator until backtest: x_presim --backend codex (median |ln err| 0.57)")
    graph_ok = (zep_mode() == "cloud") or _shim_present()
    return 0 if llm and graph_ok and backend_ok else 2


def _req(method: str, path: str, data: Any = None, timeout: int = 60, files: bool = False) -> dict:
    url = BASE + path
    headers = {}
    body = None
    if files:
        raise RuntimeError("multipart helper is in _upload")
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        err = e.read().decode(errors="replace")[:500]
        raise RuntimeError(f"{method} {path} HTTP {e.code}: {err}") from e


def _upload_ontology(project_name: str, requirement: str, seed_path: Path) -> dict:
    # Manual multipart so we don't add a dependency
    boundary = "----MiroFishBoundary7MA4YWxkTrZu0gW"
    parts: list[bytes] = []

    def field(name: str, value: str) -> None:
        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                f"{value}\r\n"
            ).encode()
        )

    field("simulation_requirement", requirement)
    field("project_name", project_name)
    content = seed_path.read_bytes()
    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="files"; filename="{seed_path.name}"\r\n'
            f"Content-Type: text/plain\r\n\r\n"
        ).encode()
        + content
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    body = b"".join(parts)
    req = urllib.request.Request(
        BASE + "/api/graph/ontology/generate",
        data=body,
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        err = e.read().decode(errors="replace")[:500]
        raise RuntimeError(f"ontology HTTP {e.code}: {err}") from e


def _wait_task(task_id: str, timeout_s: int = 600) -> dict:
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        data = _req("GET", f"/api/graph/task/{task_id}", timeout=30)
        payload = data.get("data") or data
        status = (payload.get("status") or payload.get("state") or "").lower()
        if status in {"success", "succeeded", "completed", "done"}:
            return payload
        if status in {"failed", "error"}:
            raise RuntimeError(f"task {task_id} failed: {payload}")
        time.sleep(5)
    raise TimeoutError(f"task {task_id} timed out after {timeout_s}s")


def _wait_prepare(simulation_id: str, timeout_s: int = 600, task_id: str | None = None) -> dict:
    # Pass task_id: twitter-only sims never write reddit_profiles.json, so a
    # simulation_id-only poll stays "not_started" forever.
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        body = {"simulation_id": simulation_id}
        if task_id:
            body["task_id"] = task_id
        data = _req(
            "POST",
            "/api/simulation/prepare/status",
            body,
            timeout=30,
        )
        payload = data.get("data") or data
        status = (payload.get("status") or "").lower()
        if status in {"ready", "success", "completed", "done"}:
            return payload
        if status in {"failed", "error"}:
            raise RuntimeError(f"prepare failed: {payload}")
        time.sleep(5)
    raise TimeoutError(f"prepare {simulation_id} timed out")


def _wait_run(simulation_id: str, timeout_s: int = 1800) -> dict:
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        data = _req("GET", f"/api/simulation/{simulation_id}/run-status", timeout=30)
        payload = data.get("data") or data
        status = (payload.get("runner_status") or payload.get("status") or "").lower()
        if status in {"completed", "stopped"}:
            return payload
        if status in {"failed", "error"}:
            raise RuntimeError(f"run failed: {payload}")
        time.sleep(8)
    raise TimeoutError(f"run {simulation_id} timed out")


def _extract_preds(report_text: str) -> dict:
    """Pull the required JSON block from a report, else return empty preds."""
    import re

    out = {"pred_impr": "", "pred_likes": "", "pred_replies": "", "pred_follows": "", "fix_hint": ""}
    matches = re.findall(r"\{[^{}]*\"pred_impr\"[^{}]*\}", report_text, flags=re.S)
    for raw in reversed(matches):
        try:
            obj = json.loads(raw)
        except Exception:
            continue
        if "pred_impr" in obj:
            out["pred_impr"] = obj.get("pred_impr", "")
            out["pred_likes"] = obj.get("pred_likes", "")
            out["pred_replies"] = obj.get("pred_replies", "")
            out["pred_follows"] = obj.get("pred_follows", "")
            out["fix_hint"] = str(obj.get("rationale") or obj.get("fix_hint") or "")[:240]
            return out
    return out


def _llm_json_from_report(report_text: str) -> dict | None:
    """Fallback: ask the same Gemini model to turn the MiroFish report into the JSON."""
    key = load_llm_key()
    if not key:
        return None
    body = {
        "model": LLM_MODEL_NAME,
        "messages": [{"role": "user", "content": (
            "Below is a MiroFish multi-agent simulation report about one @diceai0 X post "
            "(account median 24h impressions 57). Based ONLY on the report's simulated "
            "reactions, output one JSON object {\"pred_impr\":int,\"pred_likes\":int,"
            "\"pred_replies\":int,\"pred_follows\":int,\"rationale\":str} for 24h real metrics.\n\n"
            + report_text[:24000])}],
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }
    req = urllib.request.Request(
        LLM_BASE_URL.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        method="POST",
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                obj = json.loads(json.loads(resp.read().decode())["choices"][0]["message"]["content"])
            return {
                "pred_impr": obj.get("pred_impr", ""),
                "pred_likes": obj.get("pred_likes", ""),
                "pred_replies": obj.get("pred_replies", ""),
                "pred_follows": obj.get("pred_follows", ""),
                "fix_hint": ("[json-from-report] " + str(obj.get("rationale") or ""))[:240],
            }
        except Exception:
            time.sleep(10 * (attempt + 1))
    return None


def _ln_err(actual, pred) -> str:
    try:
        a = float(actual)
        p = float(pred)
        return f"{abs(math.log((a + 1) / (p + 1))):.3f}"
    except Exception:
        return ""


def _append_log(row: dict) -> None:
    exists = LOG_PATH.is_file()
    with LOG_PATH.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LOG_FIELDS, extrasaction="ignore")
        if not exists:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in LOG_FIELDS})


def _seed_text(post: dict) -> str:
    title = post.get("article_title") or ""
    kind = "X Article" if title else "X text post"
    return (
        f"Account: @diceai0\n"
        f"Platform: X (Twitter)\n"
        f"Kind: {kind}\n"
        f"Language: {post.get('lang')}\n"
        f"Account median 24h impressions of original posts (benchmark): 57\n"
        f"Post id: {post['post_id']}\n"
        + (f"Article title: {title}\n" if title else "")
        + "Post text:\n"
        + (post.get("text") or "")
        + "\n"
    )


def _requirement() -> str:
    return (
        "Predict the 24-hour public metrics of this real @diceai0 X post after it is published. "
        "Use the simulated Twitter agents only. Keep the world small. "
        "The account's current median 24h impressions for original posts is 57. "
        "Return a final report that includes exactly one JSON object of the form "
        '{"pred_impr": N, "pred_likes": N, "pred_replies": N, "pred_follows": N, "rationale": "..." } '
        "with integer predictions for 24-hour impressions, likes, replies, and follows."
    )


def _backend_up() -> bool:
    try:
        urllib.request.urlopen(BASE + "/api/graph/project/list", timeout=3)
        return True
    except Exception:
        return False


def ensure_rotate_proxy() -> None:
    if not ROTATE:
        return
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{ROTATE_PORT}/stats", timeout=3)
        return
    except Exception:
        pass
    subprocess.Popen(
        [sys.executable, str(ROOT / "team/scripts/gemini_rotate_proxy.py"), "--port", str(ROTATE_PORT)],
        stdout=open("/tmp/rotproxy.log", "ab"), stderr=subprocess.STDOUT, start_new_session=True,
    )
    time.sleep(2)


def start_backend(llm_key: str, zep_key: str | None) -> subprocess.Popen | None:
    ensure_rotate_proxy()
    if _backend_up():
        return None
    env = os.environ.copy()
    env["LLM_API_KEY"] = llm_key
    env["LLM_BASE_URL"] = LLM_BASE_URL
    env["LLM_MODEL_NAME"] = LLM_MODEL_NAME
    if zep_key:
        env["ZEP_API_KEY"] = zep_key
        env.pop("ZEP_BACKEND", None)
    else:
        env["ZEP_BACKEND"] = "local"
        env["ZEP_API_KEY"] = "local-no-cloud"  # placeholder, never sent anywhere
    # Do not pass optional boost keys
    env.pop("LLM_BOOST_API_KEY", None)
    env.pop("LLM_BOOST_BASE_URL", None)
    env.pop("LLM_BOOST_MODEL_NAME", None)
    env.pop("ZEP_API_URL", None)
    # Keep the report agent inside the free-tier request budget.
    env.setdefault("REPORT_AGENT_MAX_TOOL_CALLS", "2")
    env.setdefault("REPORT_AGENT_MAX_REFLECTION_ROUNDS", "1")
    log_path = Path("/tmp/mirofish-backend.log")
    logf = log_path.open("ab")
    proc = subprocess.Popen(
        ["uv", "run", "--python", str(PYTHON312), "python", "run.py"],
        cwd=str(MIROFISH_ROOT / "backend"),
        env=env,
        stdout=logf,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    t0 = time.time()
    while time.time() - t0 < 90:
        if proc.poll() is not None:
            raise RuntimeError(
                f"MiroFish backend exited early (code {proc.returncode}); see /tmp/mirofish-backend.log"
            )
        if _backend_up():
            return proc
        time.sleep(1)
    raise RuntimeError("MiroFish backend did not become ready on :5001")


def run_one(post: dict) -> dict:
    seed_dir = Path("/tmp/mirofish-seeds")
    seed_dir.mkdir(parents=True, exist_ok=True)
    seed_path = seed_dir / f"{post['post_id']}.txt"
    seed_path.write_text(_seed_text(post), encoding="utf-8")
    project_name = f"diceai0-{post['label']}-{post['post_id'][-6:]}"
    onto = _upload_ontology(project_name, _requirement(), seed_path)
    if not onto.get("success"):
        raise RuntimeError(f"ontology failed: {onto}")
    project_id = (onto.get("data") or {}).get("project_id")
    if not project_id:
        raise RuntimeError(f"no project_id in {onto}")
    built = _req(
        "POST",
        "/api/graph/build",
        {"project_id": project_id, "chunk_size": 400, "chunk_overlap": 40},
        timeout=60,
    )
    if not built.get("success"):
        raise RuntimeError(f"build start failed: {built}")
    task_id = (built.get("data") or {}).get("task_id")
    if task_id:
        _wait_task(task_id, timeout_s=900)
    project = _req("GET", f"/api/graph/project/{project_id}")
    pdata = project.get("data") or project
    graph_id = pdata.get("graph_id")
    if not graph_id:
        raise RuntimeError(f"no graph_id after build: {project}")
    created = _req(
        "POST",
        "/api/simulation/create",
        {
            "project_id": project_id,
            "graph_id": graph_id,
            "enable_twitter": True,
            "enable_reddit": False,
        },
    )
    simulation_id = (created.get("data") or {}).get("simulation_id")
    if not simulation_id:
        raise RuntimeError(f"create failed: {created}")
    prep = _req(
        "POST",
        "/api/simulation/prepare",
        {
            "simulation_id": simulation_id,
            "use_llm_for_profiles": True,
            "parallel_profile_count": 3,
        },
    )
    if not prep.get("success"):
        raise RuntimeError(f"prepare failed: {prep}")
    _wait_prepare(simulation_id, timeout_s=900, task_id=(prep.get("data") or {}).get("task_id"))
    started = _req(
        "POST",
        "/api/simulation/start",
        {
            "simulation_id": simulation_id,
            "platform": "twitter",
            "max_rounds": 8,
            "enable_graph_memory_update": False,
        },
    )
    if not started.get("success"):
        raise RuntimeError(f"start failed: {started}")
    _wait_run(simulation_id, timeout_s=1800)
    gen = _req("POST", "/api/report/generate", {"simulation_id": simulation_id})
    if not gen.get("success"):
        raise RuntimeError(f"report generate failed: {gen}")
    # poll report
    t0 = time.time()
    report_text = ""
    while time.time() - t0 < 1800:
        try:
            chk = _req("GET", f"/api/report/check/{simulation_id}", timeout=30)
        except Exception:
            time.sleep(5)
            continue
        payload = chk.get("data") or chk
        rid = payload.get("report_id") or payload.get("id")
        status = (payload.get("report_status") or payload.get("status") or "").lower()
        if rid and status == "completed":
            full = _req("GET", f"/api/report/{rid}", timeout=60)
            fdata = full.get("data") or full
            report_text = (
                fdata.get("markdown_content")
                or fdata.get("content")
                or json.dumps(fdata, ensure_ascii=False)
            )
            if report_text:
                break
        if status in {"failed", "error"}:
            raise RuntimeError(f"report failed: {payload}")
        time.sleep(6)
    if not report_text:
        raise RuntimeError("report text missing")
    preds = _extract_preds(report_text)
    if preds["pred_impr"] in ("", None):
        preds = _llm_json_from_report(report_text) or preds
    text = post.get("text") or ""
    sha = hashlib.sha256(text.encode()).hexdigest()[:10]
    row = {
        "ts_jst": datetime.now(JST).strftime("%Y-%m-%d %H:%M"),
        "surface": "article" if post.get("article_title") else "x",
        "account": "diceai0",
        "post_id": post["post_id"],
        "text_sha": sha,
        "backend": "mirofish" if zep_mode() == "cloud" else "mirofish-localzep",
        "baseline_impr": 57.0,
        "stop_rate": "",
        "pred_impr": preds["pred_impr"],
        "pred_likes": preds["pred_likes"],
        "pred_replies": preds["pred_replies"],
        "pred_follows": preds["pred_follows"],
        "top_persona": "mirofish_agents",
        "weak_persona": "",
        "fix_hint": preds["fix_hint"],
        "actual_impr": post["actual_impr"],
        "actual_likes": post["actual_likes"],
        "actual_replies": post["actual_replies"],
        "actual_follows": post.get("actual_follows") or "",
        "abs_log_err_impr": _ln_err(post["actual_impr"], preds["pred_impr"]),
        "abs_log_err_likes": _ln_err(post["actual_likes"], preds["pred_likes"]),
        "text_preview": text.replace("\n", " ")[:80],
    }
    _append_log(row)
    # save report beside the log, no secrets expected
    out_dir = ROOT / "team/metrics/mirofish-reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{post['post_id']}.md").write_text(report_text, encoding="utf-8")
    return row


def backtest() -> int:
    st = status()
    if st != 0:
        print("BACKTEST NOT STARTED — prerequisites missing (see status above).")
        print("This is not a money block (spend so far ¥0). Zep Cloud free-tier signup needs a browser agent for GitHub OAuth.")
        return st
    llm = load_llm_key()
    zep = load_zep_key() if zep_mode() == "cloud" else None
    assert llm
    posts = json.loads(POSTS_PATH.read_text())
    proc = start_backend(llm, zep)
    rows = []
    try:
        for post in posts:
            print(f"running {post['label']} {post['post_id']} ...")
            row = run_one(post)
            rows.append(row)
            print(
                f"  pred_impr={row['pred_impr']} actual={row['actual_impr']} "
                f"|ln err|={row['abs_log_err_impr']}"
            )
    finally:
        if proc is not None and proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
    errs = [float(r["abs_log_err_impr"]) for r in rows if r.get("abs_log_err_impr")]
    if errs:
        errs_sorted = sorted(errs)
        mid = errs_sorted[len(errs_sorted) // 2]
        print(f"median |ln err| impressions (mirofish, n={len(errs)}): {mid:.3f}")
        print("x_presim codex median was 0.57; adopt MiroFish only if this is lower.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["status", "backtest"])
    args = ap.parse_args()
    if args.command == "status":
        return status()
    return backtest()


if __name__ == "__main__":
    sys.exit(main())
