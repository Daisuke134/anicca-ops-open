#!/usr/bin/env python3
"""R-19 L4 sealed-evaluation promotion gate (anicca-ops #1873).

Design: files/r19-l4-sealed-eval-design-2026-12-12.md

A candidate model may be promoted only when ALL hold:
  1. Seal: the eval set file's SHA-256 equals the hash recorded in the
     manifest BEFORE evaluation (hash commitment; canonical file, whole-file
     hash, never per-item hashes of short items).
  2. Canary: every eval file carries the manifest canary GUID, and the
     canary does NOT appear in any training file (BIG-bench style filter key).
  3. Decontamination: no eval item leaks into training data. Two layers:
     exact normalized-text match, and GPT-4-report style substring probe
     (spaces/symbols stripped; an item is flagged when any of 3 deterministic
     50-char substrings appears in a training example). String matching alone
     is insufficient against paraphrase/translation (Yang et al. 2023), so a
     clean result here is necessary, not sufficient -- see design doc.
  4. Prerequisites: R-07, R-10, R-12 all marked passed in the manifest.
  5. Power: real-world DR (decision-relevance) sample n >= 1000.
  6. Effect: DR improvement over incumbent is positive and significant
     (two-proportion z-test, one-sided alpha=0.05) using manifest counts.
  7. Rollback: manifest names a rollback target + trigger thresholds;
     missing rollback plan blocks promotion.

Usage:
  python3 team/scripts/l4_sealed_eval_gate.py --manifest manifest.json
  python3 team/scripts/l4_sealed_eval_gate.py --seal eval.jsonl   # print sha256
Exit 0 = PROMOTE, 2 = BLOCKED (reasons listed), 1 = usage/IO error.
Manifest schema: see design doc. No secrets, no personal data in manifest.
"""
import argparse, hashlib, json, math, re, sys
from pathlib import Path

MIN_N = 1000
ALPHA_Z = 1.6448536269514722  # one-sided 0.05

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()

def normalize(s: str) -> str:
    return re.sub(r"[^0-9a-z぀-ヿ一-鿿]+", "", s.lower())

def substrings50(norm: str):
    """3 deterministic 50-char probes (start/middle/end), GPT-4 report style."""
    if len(norm) < 50:
        return [norm] if norm else []
    mid = (len(norm) - 50) // 2
    return [norm[:50], norm[mid:mid + 50], norm[-50:]]

def load_items(p: Path):
    items = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            items.append(str(obj.get("text", obj.get("input", ""))) if isinstance(obj, dict) else str(obj))
        except json.JSONDecodeError:
            items.append(line)
    return [t for t in items if t.strip()]

def decontaminate(eval_items, train_texts):
    """Return list of (eval_index, kind) leaks."""
    train_norm = [normalize(t) for t in train_texts]
    train_blob = "\n".join(train_norm)
    train_exact = set(train_norm)
    leaks = []
    for i, item in enumerate(eval_items):
        n = normalize(item)
        if not n:
            continue
        if n in train_exact:
            leaks.append((i, "exact"))
            continue
        if any(probe and probe in train_blob for probe in substrings50(n)):
            leaks.append((i, "substring50"))
    return leaks

Z_BETA_80 = 0.8416212335729143  # one-sided power 0.80

def detectable_delta(baseline_p, n_per_arm):
    """Smallest DR gain detectable at one-sided alpha=0.05, power=0.80
    (normal approximation, equal arms). At n=1000 and p=0.2 this is ~0.045:
    the n>=1000 gate alone cannot certify a 2pt gain."""
    return (ALPHA_Z + Z_BETA_80) * math.sqrt(2 * baseline_p * (1 - baseline_p) / n_per_arm)

def required_n_per_arm(baseline_p, delta):
    """Per-arm n for one-sided alpha=0.05, power=0.80 to detect `delta`."""
    return math.ceil((ALPHA_Z + Z_BETA_80) ** 2 * 2 * baseline_p * (1 - baseline_p) / delta ** 2)

def two_prop_z(x1, n1, x2, n2):
    """z for p_candidate - p_incumbent > 0. x=successes."""
    if n1 <= 0 or n2 <= 0:
        return float("-inf")
    p1, p2 = x1 / n1, x2 / n2
    p = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return (p1 - p2) / se if se > 0 else float("-inf")

def evaluate(manifest: dict, base: Path):
    reasons = []
    def rel(key):
        v = manifest.get(key)
        return (base / v) if v else None
    eval_path = rel("eval_set_path")
    if not eval_path or not eval_path.exists():
        reasons.append("eval_set_path missing or not found")
        eval_items = []
    else:
        actual = sha256_file(eval_path)
        if actual != manifest.get("eval_set_sha256"):
            reasons.append(f"seal mismatch: manifest {manifest.get('eval_set_sha256')} != actual {actual}")
        eval_items = load_items(eval_path)
        canary = manifest.get("canary_guid", "")
        if not canary or canary not in eval_path.read_text(encoding="utf-8"):
            reasons.append("canary GUID absent from eval set file")
    train_texts = []
    for tp in manifest.get("training_paths", []):
        p = base / tp
        if not p.exists():
            reasons.append(f"training path not found: {tp}")
            continue
        raw = p.read_text(encoding="utf-8")
        if manifest.get("canary_guid") and manifest["canary_guid"] in raw:
            reasons.append(f"canary GUID found in training file: {tp}")
        train_texts.extend(load_items(p))
    if eval_items and train_texts:
        leaks = decontaminate(eval_items, train_texts)
        if leaks:
            reasons.append(f"decontamination leaks: {len(leaks)} eval items in training data {leaks[:5]}")
    elif eval_items and not manifest.get("training_paths"):
        reasons.append("no training_paths declared; decontamination unverifiable")
    prereq = manifest.get("prerequisites", {})
    for k in ("R-07", "R-10", "R-12"):
        if prereq.get(k) != "passed":
            reasons.append(f"prerequisite {k} not passed (={prereq.get(k)!r})")
    dr = manifest.get("real_world_dr", {})
    n_c, x_c = dr.get("candidate_n", 0), dr.get("candidate_successes", 0)
    n_i, x_i = dr.get("incumbent_n", 0), dr.get("incumbent_successes", 0)
    if min(n_c, n_i) < MIN_N:
        reasons.append(f"real-world DR n too small: candidate_n={n_c} incumbent_n={n_i} (need >={MIN_N} each)")
    else:
        z = two_prop_z(x_c, n_c, x_i, n_i)
        if z < ALPHA_Z:
            reasons.append(f"DR improvement not significant: z={z:.3f} < {ALPHA_Z:.3f} (one-sided alpha=0.05)")
    rb = manifest.get("rollback", {})
    if not rb.get("target") or not rb.get("trigger"):
        reasons.append("rollback plan incomplete: need rollback.target and rollback.trigger")
    return reasons

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest")
    ap.add_argument("--seal", help="print SHA-256 of a canonical eval file and exit")
    ap.add_argument("--power", nargs=2, type=float, metavar=("BASELINE_P", "DELTA"),
                    help="print required n/arm and the delta detectable at n=1000/arm")
    a = ap.parse_args(argv)
    if a.power:
        p, delta = a.power
        print(f"baseline_p={p} delta={delta}: required n/arm={required_n_per_arm(p, delta)} "
              f"(one-sided alpha=0.05, power=0.80); detectable delta at n=1000/arm="
              f"{detectable_delta(p, MIN_N):.4f}")
        return 0
    if a.seal:
        print(sha256_file(Path(a.seal)))
        return 0
    if not a.manifest:
        ap.error("--manifest or --seal required")
    mp = Path(a.manifest)
    try:
        manifest = json.loads(mp.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"ERROR: cannot read manifest: {e}")
        return 1
    reasons = evaluate(manifest, mp.parent)
    if reasons:
        print("BLOCKED")
        for r in reasons:
            print(f"- {r}")
        return 2
    print("PROMOTE: seal, canary, decontamination, prerequisites, n>=1000, significant DR gain, rollback plan all verified")
    return 0

if __name__ == "__main__":
    sys.exit(main())
