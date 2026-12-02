#!/usr/bin/env python3
"""Promo-text carry check (Issue #1314).

Problem: when a new App Store version goes live, its promotionalText is NOT
carried from the previous live version; the new version keeps whatever text it
had at creation time. Measured 4x on 2026-11-28..29 (Anicca 1.11.2 en-GB/AU/CA,
Sleep Reset 1.0.5 en-US, Thankful 1.0.4 en-US, Anicca 1.11.3 zh-Hans). Each
regression silently cancels a running ASO test.

Behaviour:
- For each app, compare promotionalText per locale between the newest
  READY_FOR_SALE version and the previous READY_FOR_SALE version.
- Print carry differences and expired claims in the newest live copy.
- With --apply, report a carry candidate if the current text matches
  --snapshot-file and the previous text passes the stale-copy check.

Data source: `bash team/scripts/ascx.sh versions list` /
`localizations list` JSON output. The JSON extraction is tolerant of nesting
(data/attributes wrappers) so the comparison core can be unit-tested offline
with fixtures (--fixture <json>).

Exit codes: 0 = clean, 1 = carry differences or stale live copy,
2 = fetch/apply error.
"""
import argparse
import calendar
import json
import re
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

APPS = {
    "Anicca": "6755129214",
    "Honne": "6759667221",
    "Thankful": "6759514159",
    "Dhamma Quotes": "6757726663",
    "Sleep Reset": "6762143790",
    "STUDIO CHERIE": "6766485903",
}

JST = ZoneInfo("Asia/Tokyo")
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

def run_ascx(args):
    cmd = ["bash", "team/scripts/ascx.sh"] + args
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"ascx {' '.join(args)} failed: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout)

def versions_for_app(app_id):
    data = run_ascx(["versions", "list", "--app", app_id])
    items = data.get("data", data) if isinstance(data, dict) else data
    ready = []
    for v in items or []:
        attrs = v.get("attributes", v) if isinstance(v, dict) else {}
        state = attrs.get("appStoreState") or attrs.get("versionState") or ""
        if "READY_FOR_SALE" in str(state).upper():
            ready.append(v)
    # newest first by createdDate when present, else list order
    ready.sort(key=lambda v: (v.get("attributes", v).get("createdDate") or ""), reverse=True)
    return ready

def localizations_for_version(version_id):
    data = run_ascx(["localizations", "list", "--version", version_id])
    items = data.get("data", data) if isinstance(data, dict) else data
    return items or []

def check_app(name, app_id, snapshot, now=None):
    now = now or datetime.now(timezone.utc)
    versions = versions_for_app(app_id)
    if not versions:
        return {"app": name, "diffs": [], "stale": {}, "note": "no READY_FOR_SALE versions"}
    vid = lambda v: v.get("id") or v.get("attributes", {}).get("id")
    new_id = vid(versions[0])
    new_map = extract_promo_by_locale(localizations_for_version(new_id))
    stale = stale_locales(new_map, app_id, now)
    if len(versions) == 1:
        return {"app": name, "diffs": [], "stale": stale, "note": "only 1 READY_FOR_SALE version"}
    prev_id = vid(versions[1])
    prev_map = extract_promo_by_locale(localizations_for_version(prev_id))
    diffs = diff_locales(prev_map, new_map)
    for d in diffs:
        pre = (snapshot or {}).get(app_id, {}).get(d["locale"])
        ok, reason = should_apply(d["prev"], d["new"], pre)
        if ok and stale_claims(d["prev"], app_id, d["locale"], now):
            ok, reason = False, "stale_previous_text"
        d["apply_eligible"] = ok
        d["guard"] = reason
    return {"app": name, "new_version_id": new_id, "prev_version_id": prev_id, "diffs": diffs, "stale": stale}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="copy prev text where guard passes (requires snapshot)")
    ap.add_argument("--snapshot-file", default=None, help="JSON {app_id: {locale: pre_release_text}}")
    ap.add_argument("--fixture", default=None, help="offline fixture JSON: {app_id?: id, prev:[locs], new:[locs]}")
    args = ap.parse_args()
    now = datetime.now(timezone.utc)
    snapshot = {}
    if args.snapshot_file:
        with open(args.snapshot_file) as f:
            snapshot = json.load(f)
    if args.fixture:
        with open(args.fixture) as f:
            fx = json.load(f)
        prev_map = extract_promo_by_locale(fx["prev"])
        new_map = extract_promo_by_locale(fx["new"])
        diffs = diff_locales(prev_map, new_map)
        print(f"fixture: {len(diffs)} differing locale(s)")
        for d in diffs:
            print(f"  {d['locale']}: prev={d['prev']!r} new={d['new']!r}")
        stale = stale_locales(new_map, fx.get("app_id"), now)
        print_stale("fixture", stale)
        print(f"fixture: {len(stale)} stale locale(s)")
        return 1 if diffs or stale else 0
    total_diffs = 0
    total_stale = 0
    for name, app_id in APPS.items():
        try:
            res = check_app(name, app_id, snapshot, now)
        except Exception as e:
            print(f"{name} ({app_id}): ERROR {e}")
            return 2
        if res.get("note"):
            print(f"{name}: {res['note']}")
        print_stale(name, res["stale"])
        total_stale += len(res["stale"])
        for d in res["diffs"]:
            total_diffs += 1
            print(f"{name}: DIFF {d['locale']} prev={str(d['prev'])[:60]!r} new={str(d['new'])[:60]!r} guard={d['guard']}")
            if args.apply and d["apply_eligible"]:
                print(f"  APPLY candidate for {name} {d['locale']}: previous text passed the snapshot and stale-copy guards")
    print(f"total differing locales: {total_diffs}")
    print(f"total stale locales: {total_stale}")
    return 1 if total_diffs or total_stale else 0

if __name__ == "__main__":
    sys.exit(main())
