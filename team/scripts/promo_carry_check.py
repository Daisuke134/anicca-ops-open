#!/usr/bin/env python3
"""Promo-text carry check (Issue #1314).

Problem: when a new App Store version goes live, its promotionalText is NOT
carried from the previous live version; the new version keeps whatever text it
had at creation time. Measured 5x through 2026-12-07 (Anicca 1.11.2 en-GB/AU/CA,
Sleep Reset 1.0.5 en-US, Thankful 1.0.4 en-US, Anicca 1.11.3 zh-Hans, Anicca
1.11.5 da/nl-NL/no/pl/pt-PT/ru/sv/tr/uk/vi). Each regression silently cancels a
running ASO test.

Acceptance (anicca-ops#1314 comment 2026-12-07):
- For the 6 apps, compare promotionalText of the newest READY_FOR_DISTRIBUTION
  version against the previous live version and print DIFF per locale.
- Exit 1 and append a team/BLOCKERS.md line for any locale where the OLD text
  was edited (shipped) within the last 14 days and the NEW version differs.
- Never auto-write App Store Connect (参謀 is the single ASC writer): report
  only. A deliberate change (new text was itself recently shipped, e.g. a
  1.12.0 twin copy) is classified DELIBERATE and never blocks.
- Unit-tested offline with fixtures.

Detection logic per differing locale:
- NEW_LOCALE   previous live version had no text (a new storefront, not a carry bug)
- DROPPED      new version has empty text (carry loss if the old text was recent)
- DELIBERATE   the new text was itself shipped inside the window (intentional)
- REGRESSION   old text was shipped inside the window, new text was not re-shipped
- DIFF         both differ but the old text is older than the window (report only)

Data source: `bash team/scripts/ascx.sh versions list` / `localizations list`.
Edit dates come from the repo's ship-proof JSON (`shipped_at` or the dated
filename) — the record of each promo edit. The comparison core is unit-testable
offline with fixtures (--fixture).

Exit codes: 0 = clean, 1 = carry regression or stale live copy,
2 = fetch/apply error.
"""
import argparse
import calendar
import glob
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

JST = ZoneInfo("Asia/Tokyo")

APPS = {
    "Anicca": "6755129214",
    "Honne": "6759667221",
    "Thankful": "6759514159",
    "Dhamma Quotes": "6757726663",
    "Sleep Reset": "6762143790",
    "STUDIO CHERIE": "6766485903",
}

# App name -> marketing marketing/<dir>/aso ship-proof directory.
APP_DIRS = {
    "Anicca": "anicca",
    "Honne": "honne",
    "Thankful": "thankful",
    "Dhamma Quotes": "dhamma-quotes",
    "Sleep Reset": "sleep-reset",
    "STUDIO CHERIE": "studio-cherie",
}

LIVE_STATES = {"READY_FOR_SALE", "READY_FOR_DISTRIBUTION"}

# #1314 and files/onboarding-paywall-loop/campaign-removal-2026-11-29.md
CALMER_HOLIDAYS_END = datetime(2026, 11, 29, 10, 40, tzinfo=timezone.utc)
CALMER_HOLIDAYS = re.compile(
    r"\b(?:21 days of |2026 )?calmer holidays\b|21日間のおだやかな年末", re.I
)
MONTHS = {
    spelling.lower(): month
    for month in range(1, 13)
    for spelling in (calendar.month_name[month], calendar.month_abbr[month])
}
DEADLINE = re.compile(
    r"\b(?:through|until|ends(?: on)?|expires(?: on)?)\s+"
    r"(?:(?P<iso>\d{4}-\d{2}-\d{2})|"
    r"(?P<month>[a-z]+)\.?\s+(?P<day>\d{1,2})(?:st|nd|rd|th)?"
    r"(?:,?\s+(?P<year>\d{4}))?)\b"
    r"|(?:(?P<jp_year>\d{4})年)?(?P<jp_month>\d{1,2})[月/]"
    r"(?P<jp_day>\d{1,2})日?\s*まで",
    re.I,
)
SEASON = re.compile(
    r"\b(?P<name>spring|summer|fall|autumn|winter|holiday season)\s+(?P<year>\d{4})\b",
    re.I,
)
SEASON_END = {
    "spring": (0, 5, 31), "summer": (0, 8, 31), "fall": (0, 11, 30),
    "autumn": (0, 11, 30), "winter": (1, 2, None), "holiday season": (0, 12, 31),
}
US_THANKSGIVING = re.compile(r"\bthanksgiving(?:\s+week)?(?:\s+(\d{4}))?\b", re.I)

DEFAULT_WINDOW_DAYS = 14


# --------------------------------------------------------------------------- #
# Stale-copy detection (event / deadline / season already in the past)        #
# --------------------------------------------------------------------------- #
def nearest_date(today, end_for_year):
    """Resolve yearless copy around New Year against the nearest occurrence."""
    candidates = []
    for year in (today.year - 1, today.year, today.year + 1):
        try:
            candidates.append(end_for_year(year))
        except ValueError:
            continue
    return min(candidates, key=lambda day: (abs(day - today), -day.toordinal()), default=None)


def deadline_date(match, today):
    if match["iso"]:
        return date.fromisoformat(match["iso"])
    month = int(match["jp_month"]) if match["jp_month"] else MONTHS.get(match["month"].lower())
    if month is None:
        return None
    day = int(match["day"] or match["jp_day"])
    year = match["year"] or match["jp_year"]
    return date(int(year), month, day) if year else nearest_date(today, lambda y: date(y, month, day))


def thanksgiving_end(year, week):
    first = date(year, 11, 1)
    return first + timedelta(days=(3 - first.weekday()) % 7 + 21 + (3 if week else 0))


def stale_claims(text, app_id, locale, now):
    """Return review reasons for source-backed events and supported date phrases."""
    text = text or ""
    today = now.astimezone(JST).date()
    reasons = []
    if app_id == APPS["Anicca"] and now >= CALMER_HOLIDAYS_END and CALMER_HOLIDAYS.search(text):
        reasons.append(f"event 6840220033 ended {CALMER_HOLIDAYS_END.isoformat()}")

    for match in DEADLINE.finditer(text):
        try:
            end = deadline_date(match, today)
        except ValueError:
            continue
        if end and end < today:
            reasons.append(f"deadline {match[0]!r} passed ({end})")

    # Northern meteorological seasons for supported storefronts. Winter starts in the named year.
    if locale in {"en-US", "en-GB", "en-CA"}:
        for match in SEASON.finditer(text):
            offset, month, day = SEASON_END[match["name"].lower()]
            year = int(match["year"]) + offset
            try:
                end = date(year, month, day or calendar.monthrange(year, month)[1])
            except ValueError:
                continue
            if end < today:
                reasons.append(f"season {match[0]!r} ended ({end})")

    if locale == "en-US":
        for match in US_THANKSGIVING.finditer(text):
            week = "week" in match[0].lower()
            try:
                end = (thanksgiving_end(int(match[1]), week) if match[1]
                       else nearest_date(today, lambda year: thanksgiving_end(year, week)))
            except (ValueError, OverflowError):
                continue
            if end and end < today:
                reasons.append(f"holiday {match[0]!r} ended ({end})")
    return reasons


def stale_locales(promos, app_id, now):
    return {
        locale: reasons
        for locale, promo in sorted(promos.items())
        if (reasons := stale_claims(promo, app_id, locale, now))
    }


def print_stale(app, stale):
    for locale, reasons in stale.items():
        for reason in reasons:
            print(f"{app}: STALE {locale} {reason}")


# --------------------------------------------------------------------------- #
# ASC data extraction                                                         #
# --------------------------------------------------------------------------- #
def extract_promo_by_locale(localizations):
    """Return {locale: promotionalText} from a list of localization dicts,
    tolerating ASC JSON shapes: attributes.promotionalText / promotionalText,
    locale under attributes.locale / locale."""
    out = {}
    for loc in localizations or []:
        attrs = loc.get("attributes", loc) if isinstance(loc, dict) else {}
        locale = attrs.get("locale") or loc.get("locale")
        if not locale:
            continue
        out[locale] = attrs.get("promotionalText") or ""
    return out


def diff_locales(prev, new):
    """Locales where prev and new promotionalText differ (incl. missing)."""
    diffs = []
    for locale in sorted(set(prev) | set(new)):
        p, n = prev.get(locale), new.get(locale)
        if p != n:
            diffs.append({"locale": locale, "prev": p, "new": n})
    return diffs


def should_apply(prev_text, new_text, pre_release_text):
    """Apply guard from Issue #1314: copy prev -> new only when the new
    version's text still equals its pre-release snapshot value. If there is
    no snapshot, or the text was edited after release, never overwrite."""
    if pre_release_text is None:
        return False, "no_pre_release_snapshot"
    if new_text != pre_release_text:
        return False, "post_release_edit"
    if prev_text == new_text:
        return False, "no_diff"
    return True, "ok"


def _version_state(attrs):
    """Live marker from either appVersionState (newer API) or appStoreState."""
    return {
        str(attrs.get("appVersionState") or "").upper(),
        str(attrs.get("appStoreState") or "").upper(),
    }


def versions_for_app(app_id, fetch=None):
    data = (fetch or run_ascx)(["versions", "list", "--app", app_id])
    items = data.get("data", data) if isinstance(data, dict) else data
    ready = []
    for v in items or []:
        attrs = v.get("attributes", v) if isinstance(v, dict) else {}
        if _version_state(attrs) & LIVE_STATES:
            ready.append(v)
    # newest first by createdDate when present, else list order
    ready.sort(key=lambda v: (v.get("attributes", v).get("createdDate") or ""), reverse=True)
    return ready


def localizations_for_version(version_id, fetch=None):
    data = (fetch or run_ascx)(["localizations", "list", "--version", version_id])
    items = data.get("data", data) if isinstance(data, dict) else data
    return items or []


def run_ascx(args):
    cmd = ["bash", "team/scripts/ascx.sh"] + args
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"ascx {' '.join(args)} failed: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout)


# --------------------------------------------------------------------------- #
# Ship-proof edit dates (the record of each promo edit)                       #
# --------------------------------------------------------------------------- #
_DATE_IN_NAME = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
_DATE_COMPACT = re.compile(r"(20\d{2})(\d{2})(\d{2})")
_APP_KEYWORDS = (
    ("anicca", "Anicca"), ("honne", "Honne"), ("thankful", "Thankful"),
    ("dhamma", "Dhamma Quotes"), ("sleep", "Sleep Reset"),
    ("cherie", "STUDIO CHERIE"),
)


def _date_from_path(path):
    m = _DATE_IN_NAME.search(os.path.basename(path))
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    m = _DATE_COMPACT.search(os.path.basename(path))
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    return None


def _date_from_shipped(shipped):
    if not shipped:
        return None
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(shipped))
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def _app_from_entry(entry, default_app):
    name = str(entry.get("app") or "").lower()
    for keyword, app in _APP_KEYWORDS:
        if keyword in name:
            return app
    return default_app


def load_proof_index(root="."):
    """Map (app_name, locale, new_text) -> latest ship date we recorded.

    Ship-proof files live in marketing/<dir>/aso/ (some cover several apps).
    The text recorded under `new` is a promo we deliberately shipped; the date
    comes from `shipped_at` when present, else the dated filename."""
    index = {}
    for path in glob.glob(os.path.join(root, "marketing", "*", "aso", "**", "*.json"), recursive=True):
        try:
            with open(path) as f:
                data = json.load(f)
        except Exception:
            continue
        default_app = next((a for k, a in _APP_KEYWORDS if k in path.lower()), None)
        if isinstance(data, list):
            entries = data
        elif isinstance(data, dict) and isinstance(data.get("changes"), list):
            entries = data["changes"]
        elif isinstance(data, dict) and data.get("locale"):
            entries = [data]
        else:
            continue
        file_date = _date_from_path(path)
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            locale = entry.get("locale")
            text = entry.get("new")
            if not locale or not text:
                continue
            app = _app_from_entry(entry, default_app)
            if not app:
                continue
            when = _date_from_shipped(entry.get("shipped_at")) or file_date
            if when is None:
                continue
            key = (app, locale, text)
            if key not in index or when > index[key]:
                index[key] = when
    return index


def make_edit_resolver(root="."):
    """Return fn(app_name, locale, text) -> date | None from the proof index."""
    index = load_proof_index(root)

    def resolve(app_name, locale, text):
        if not text:
            return None
        return index.get((app_name, locale, text))

    return resolve


# --------------------------------------------------------------------------- #
# Carry classification                                                        #
# --------------------------------------------------------------------------- #
def classify_diff(prev, new, prev_edit, new_edit, now, window_days=DEFAULT_WINDOW_DAYS):
    """Classify one differing locale. Returns (kind, reason).

    window_start = today - window_days. "old edited recently" = prev_edit is a
    date on/after window_start. A deliberate change is the new text itself
    shipped inside the window and no older than the old text's ship date."""
    start = now.astimezone(JST).date() - timedelta(days=window_days)
    prev_recent = bool(prev_edit and prev_edit >= start)
    new_recent = bool(new_edit and new_edit >= start)
    deliberate = bool(new_recent and (prev_edit is None or new_edit > prev_edit))

    if not prev and new:
        return "NEW_LOCALE", "previous live version had no text"
    if prev and not new:
        if prev_recent:
            return "REGRESSION", f"new version dropped text shipped {prev_edit} (within {window_days}d)"
        return "DROPPED", "new version has no promo text"
    if prev == new:
        return "SAME", ""
    if deliberate:
        return "DELIBERATE", f"new text shipped {new_edit} (>= old {prev_edit}); intentional"
    if prev_recent:
        return "REGRESSION", f"old text shipped {prev_edit} within {window_days}d, new text not re-shipped"
    return "DIFF", "old text older than window; report only"


def check_app(name, app_id, snapshot, now=None, edit_resolver=None, fetch=None):
    now = now or datetime.now(timezone.utc)
    versions = versions_for_app(app_id, fetch)
    if not versions:
        return {"app": name, "diffs": [], "stale": {}, "regressions": [],
                "note": "no live (READY_FOR_DISTRIBUTION) versions"}
    vid = lambda v: v.get("id") or v.get("attributes", {}).get("id")
    new_id = vid(versions[0])
    new_map = extract_promo_by_locale(localizations_for_version(new_id, fetch))
    stale = stale_locales(new_map, app_id, now)
    result = {"app": name, "new_version_id": new_id, "diffs": [], "stale": stale,
              "regressions": []}
    if len(versions) == 1:
        result["note"] = "only 1 live version"
        return result
    prev_id = vid(versions[1])
    prev_map = extract_promo_by_locale(localizations_for_version(prev_id, fetch))
    diffs = diff_locales(prev_map, new_map)
    for d in diffs:
        pre = (snapshot or {}).get(app_id, {}).get(d["locale"])
        ok, reason = should_apply(d["prev"], d["new"], pre)
        if ok and stale_claims(d["prev"], app_id, d["locale"], now):
            ok, reason = False, "stale_previous_text"
        prev_edit = edit_resolver(name, d["locale"], d["prev"]) if edit_resolver else None
        new_edit = edit_resolver(name, d["locale"], d["new"]) if edit_resolver else None
        kind, why = classify_diff(d["prev"], d["new"], prev_edit, new_edit, now)
        d.update({
            "apply_eligible": ok, "guard": reason, "kind": kind, "reason": why,
            "prev_edit": prev_edit.isoformat() if prev_edit else None,
            "new_edit": new_edit.isoformat() if new_edit else None,
        })
        if kind == "REGRESSION":
            result["regressions"].append({
                "locale": d["locale"], "prev": d["prev"], "new": d["new"],
                "prev_edit": d["prev_edit"],
                "prev_version_id": prev_id, "new_version_id": new_id,
            })
    result["prev_version_id"] = prev_id
    result["diffs"] = diffs
    return result


# --------------------------------------------------------------------------- #
# BLOCKERS.md line writing (idempotent)                                       #
# --------------------------------------------------------------------------- #
def _blocker_key(app, locale, prev_version_id, new_version_id):
    return f"PROMO-CARRY {app} {locale} {str(prev_version_id)[:8]}->{str(new_version_id)[:8]}"


def write_blockers(path, regressions, now):
    """Append one BLOCKERS.md row per regression, skipping keys already present."""
    if not regressions:
        return 0
    existing = ""
    if os.path.exists(path):
        with open(path) as f:
            existing = f.read()
    stamp = now.astimezone(JST).strftime("%Y-%m-%d %H:%M")
    added_lines = []
    for r in regressions:
        key = _blocker_key(r["app"], r["locale"], r["prev_version_id"], r["new_version_id"])
        if key in existing or key in "\n".join(added_lines):
            continue
        prev_excerpt = (r["prev"] or "")[:80].replace("|", "/")
        new_excerpt = (r["new"] or "")[:80].replace("|", "/")
        added_lines.append(
            f"- {stamp} JST | promo_carry_check | {key} | newest READY_FOR_DISTRIBUTION "
            f"promo differs from the previous live text shipped {r['prev_edit']} "
            f"(within 14d) and was not re-shipped. prev={prev_excerpt!r} "
            f"new={new_excerpt!r} | owner 参謀 (single ASC writer): restore the previous "
            f"text on the live version, or record a ship-proof to mark it deliberate"
        )
    if added_lines:
        prefix = "" if (not existing or existing.endswith("\n")) else "\n"
        with open(path, "a") as f:
            f.write(prefix + "\n".join(added_lines) + "\n")
    return len(added_lines)


# --------------------------------------------------------------------------- #
# CLI                                                                         #
# --------------------------------------------------------------------------- #
def run_fixture(path, now):
    with open(path) as f:
        fx = json.load(f)
    prev_map = extract_promo_by_locale(fx["prev"])
    new_map = extract_promo_by_locale(fx["new"])
    proof_dates = fx.get("proof_dates") or {}

    def resolver(_app, locale, text):
        entry = proof_dates.get(locale) or {}
        which = "prev" if text == prev_map.get(locale) else "new"
        value = entry.get(which)
        return date.fromisoformat(value) if value else None

    diffs = diff_locales(prev_map, new_map)
    print(f"fixture: {len(diffs)} differing locale(s)")
    regressions = 0
    for d in diffs:
        prev_edit = resolver(None, d["locale"], d["prev"])
        new_edit = resolver(None, d["locale"], d["new"])
        kind, why = classify_diff(d["prev"], d["new"], prev_edit, new_edit, now)
        regressions += kind == "REGRESSION"
        print(f"  {d['locale']}: [{kind}] prev={d['prev']!r} new={d['new']!r} ({why})")
    stale = stale_locales(new_map, fx.get("app_id"), now)
    print_stale("fixture", stale)
    print(f"fixture: {len(stale)} stale locale(s), {regressions} carry regression(s)")
    return 1 if regressions or stale else 0


def main():
    ap = argparse.ArgumentParser(description="Promo-text carry check (#1314), detect only.")
    ap.add_argument("--apply", action="store_true",
                    help="print apply candidates where the snapshot+stale guards pass (never writes ASC)")
    ap.add_argument("--snapshot-file", default=None, help="JSON {app_id: {locale: pre_release_text}}")
    ap.add_argument("--fixture", default=None, help="offline fixture JSON: {app_id?, prev:[locs], new:[locs], proof_dates?}")
    ap.add_argument("--days", type=int, default=DEFAULT_WINDOW_DAYS, help="recent-edit window (default 14)")
    ap.add_argument("--blockers-file", default="team/BLOCKERS.md", help="file to append regression rows to")
    ap.add_argument("--no-blockers", action="store_true", help="report regressions without writing BLOCKERS.md")
    ap.add_argument("--root", default=".", help="repo root for ship-proof discovery")
    args = ap.parse_args()
    now = datetime.now(timezone.utc)
    snapshot = {}
    if args.snapshot_file:
        with open(args.snapshot_file) as f:
            snapshot = json.load(f)
    if args.fixture:
        return run_fixture(args.fixture, now)

    resolver = make_edit_resolver(args.root)
    total_diffs = total_stale = total_reg = 0
    all_regressions = []
    for name, app_id in APPS.items():
        try:
            res = check_app(name, app_id, snapshot, now, edit_resolver=resolver)
        except Exception as e:
            print(f"{name} ({app_id}): ERROR {e}")
            return 2
        if res.get("note"):
            print(f"{name}: {res['note']}")
        print_stale(name, res["stale"])
        total_stale += len(res["stale"])
        for d in res["diffs"]:
            total_diffs += 1
            d["app"] = name
            marker = "DIFF" if d["kind"] not in ("REGRESSION", "DELIBERATE") else d["kind"]
            print(f"{name}: {marker} {d['locale']} [{d['kind']}] "
                  f"prev={str(d['prev'])[:50]!r} new={str(d['new'])[:50]!r} "
                  f"prev_edit={d['prev_edit']} ({d['reason']})")
            if d["kind"] == "REGRESSION":
                all_regressions.append({**d, "app": name})
            if args.apply and d["apply_eligible"]:
                print(f"  APPLY candidate for {name} {d['locale']}: guards passed (report only, never writes ASC)")
    total_reg = len(all_regressions)
    if total_reg and not args.no_blockers:
        written = write_blockers(args.blockers_file, all_regressions, now)
        print(f"wrote {written} BLOCKERS.md row(s) to {args.blockers_file}")
    print(f"total differing locales: {total_diffs}")
    print(f"total stale locales: {total_stale}")
    print(f"total carry regressions: {total_reg}")
    return 1 if total_reg or total_stale else 0


if __name__ == "__main__":
    sys.exit(main())
