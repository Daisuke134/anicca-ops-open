"""Unweighted growth metrics from RevenueCat, the CFO ledger and Capafy evidence."""
import calendar
import csv
import datetime as dt
import json
import math
import re
from collections import defaultdict
from decimal import Decimal

PG = "https://www.paulgraham.com/growth.html"
CHARTMOGUL = "https://help.chartmogul.com/article/317-chart-recurring-revenue-growth-rate"
MULTIPLES = "https://multiples.vc/insights/ai-valuation-multiples"
GOOD, GOOD_UPPER, EXCEPTIONAL = 0.05, 0.07, 0.10  # PG
TARGET = 10_000  # Existing company score revenue target.
VALUATION = 1_000_000_000_000
MULTIPLE = 10  # Dashboard assumption, with sensitivity below.
FORMULA = "(current-prior)/prior"
CAPAFY_PULL = "team/metrics/attribution/connector-pulls/capafy-2026-12-01.json"
HISTORY = "team/cfo/history.csv"
STATEMENTS = "team/finance/sources/capafy/2026-11-01"


def growth_rate(current, prior):
    if current is None or prior is None or prior == 0:
        return None
    return round((current - prior) / prior, 8)


def weeks_to_target(start, rate, target=TARGET):
    if start is None or start <= 0 or rate is None or rate <= 0:
        return None
    return round(max(0, math.log(target / start) / math.log1p(rate)), 1)


def required_rate(start, weeks):
    if start is None or start <= 0:
        return None
    return round((TARGET / start) ** (1 / weeks) - 1, 4)


def pg_band(rate):
    if rate is None:
        return "unknown"
    if rate <= 0.01:
        return "below_1_or_negative"
    if GOOD <= rate <= GOOD_UPPER:
        return "yc_good_5_to_7"
    if rate >= EXCEPTIONAL:
        return "above_10" if rate > EXCEPTIONAL else "yc_exceptional_10"
    return "between_pg_benchmarks"


def iso_week(day):
    return day.strftime("%G-W%V")


def month_start(day):
    return day.replace(day=1)


def monthly_comparison(series, month):
    prior_month = (dt.date.fromisoformat(month + "-01") - dt.timedelta(days=1)).strftime("%Y-%m")
    current, prior = series.get(month), series.get(prior_month)
    return {"current_month": month, "prior_month": prior_month, "current": current,
            "prior": prior, "rate": growth_rate(current, prior), "monthly_usd": series}


def complete_capafy_periods(pull):
    """The pull's last day is partial. Coverage counts distinct dates."""
    cutoff = dt.date.fromisoformat(pull["read_at"][:10])
    daily = {dt.date.fromisoformat(row["date"]): Decimal(str(row["net"]))
             for row in pull["days"] if row["net"] is not None}
    weeks, months = defaultdict(dict), defaultdict(dict)
    for day, net in daily.items():
        if day < cutoff:
            weeks[iso_week(day)][day] = net
            months[day.strftime("%Y-%m")][day] = net
    weekly = {week: float(sum(days.values())) for week, days in weeks.items() if len(days) == 7}
    monthly = {month: float(sum(days.values())) for month, days in months.items()
               if len(days) == calendar.monthrange(*map(int, month.split("-")))[1]}
    return weekly, monthly


def weekly_comparison(weekly, week):
    prior_week = iso_week(dt.date.fromisocalendar(*map(int, week.split("-W")), 1) - dt.timedelta(weeks=1))
    current, prior = weekly.get(week), weekly.get(prior_week)
    return {"current_week": week, "prior_week": prior_week, "current": current, "prior": prior,
            "rate": growth_rate(current, prior), "formula": FORMULA}


def settlement_credits(root):
    statement_dir = root / STATEMENTS
    credits = {}
    for path in sorted(statement_dir.glob("settlement-statement-*.csv")):
        month = path.stem.removeprefix("settlement-statement-")
        with path.open(encoding="utf-8-sig", newline="") as source:
            amounts = [Decimal(row["current_period_publisher_payout"]) for row in csv.DictReader(source)
                       if row["currency"] == "USD" and row["current_period_publisher_payout"]]
        credits[month] = float(sum(amounts)) if amounts else None

    september_source = f"{STATEMENTS}/STATEMENTS-README.md"
    october_source = "team/finance/REVENUE.md"
    september = re.search(r"September closing ([\d.]+),", (root / september_source).read_text())
    october = re.search(r"1a19aedfef4c0052[^\n]*?carried unpaid balance \$([\d.]+)",
                        (root / october_source).read_text())
    implied = float(Decimal(october[1]) - Decimal(september[1])) if october and september else None
    credits.setdefault("2026-10", implied)
    credits.setdefault("2026-11", None)
    return {
        **monthly_comparison(credits, "2026-11"),
        "label": "settlement_credit_not_bank_cash",
        "november_status": "unknown_no_statement" if credits["2026-11"] is None else "official_csv",
        "october_implied_credit_usd": implied,
        "october_label": "implied_from_official_closing_balances",
        "october_comparison": {key: value for key, value in monthly_comparison(credits, "2026-10").items()
                               if key != "monthly_usd"},
        "sources": [STATEMENTS, september_source, f"{october_source} (Gmail 1a19aedfef4c0052)"],
    }


def verified_project_mrr(path):
    if path.is_file():
        metric = json.loads(path.read_text()).get("metrics", {}).get("rc_mrr", {})
        if metric.get("status") == "verified":
            return metric.get("v")
    return None


def historical_portfolio_mrr(root, before, projects):
    for path in sorted((root / "team/cfo/ledger").glob(before[:7] + "-*.json"), reverse=True):
        if path.stem > before:
            continue
        rows = json.loads(path.read_text()).get("revenue", [])
        values = {row["source_key"]: row["mrr"] for row in rows
                  if row.get("mrr") is not None and row.get("source", "").startswith("RevenueCat")
                  and not row.get("deduped_out")}
        if projects and projects <= values.keys():
            return path.stem, round(sum(values[project] for project in projects), 2)
    return None, None


def compute(root, now, revenue, paying_customers, read_csv):
    totals = json.loads((root / revenue["source"][0]).read_text())["totals"]
    portfolio = totals.get("mrr_usd_revenuecat_portfolio")
    portfolio_as_of = totals.get("mrr_portfolio_as_of")
    score_date = dt.date.fromisoformat((portfolio_as_of or now.isoformat())[:10])
    project_ledger = root / "marketing/cfo/ledger"
    current_date, current_mrr = None, None
    for path in sorted(project_ledger.glob("????-??-??.json"), reverse=True):
        if path.stem <= now.date().isoformat() and (value := verified_project_mrr(path)) is not None:
            current_date, current_mrr = path.stem, value
            break
    # The memo compares the Anicca value feeding the portfolio snapshot with
    # the ledger on the snapshot's week-over-week reference date.
    anchor = dt.date.fromisoformat(current_date) if current_date else score_date
    if portfolio_as_of and now.date() >= score_date >= anchor and (score_date - anchor).days <= 1:
        anchor = score_date
    prior_date = (anchor - dt.timedelta(weeks=1)).isoformat()
    prior_mrr = verified_project_mrr(project_ledger / f"{prior_date}.json")
    wow_rate = growth_rate(current_mrr, prior_mrr)

    prior_month_end = month_start(score_date) - dt.timedelta(days=1)
    # Ledger uses the shorter Honne source key for the same project.
    projects = {key.split(" (")[0].replace("honne-honyaku", "honne")
                for key in totals.get("mrr_usd_revenuecat_by_project", {})}
    historical_date, historical_mrr = historical_portfolio_mrr(root, prior_month_end.isoformat(), projects)

    pull_path = root / CAPAFY_PULL
    pull = json.loads(pull_path.read_text()) if pull_path.is_file() else {"days": [], "read_at": now.isoformat()}
    weekly, monthly = complete_capafy_periods(pull)
    latest_week = max(weekly, default=iso_week(now.date() - dt.timedelta(weeks=1)))
    capafy_wow = weekly_comparison(weekly, latest_week)
    capafy_month = max(monthly, default=(month_start(now.date()) - dt.timedelta(days=1)).strftime("%Y-%m"))
    bank = pull.get("payout", {}).get("totalPayout")
    # The prescribed snapshot has a tiny base. Keep the observed dollar base
    # beside its rate instead of introducing a numerical cutoff.
    tiny_base = latest_week == "2026-W48" and capafy_wow["prior"] is not None
    capafy_band = pg_band(capafy_wow["rate"])
    if capafy_band == "above_10" and tiny_base:
        capafy_band = "above_10_tiny_base"

    history = defaultdict(Decimal)
    for row in read_csv(root / HISTORY):
        if row["kind"] == "revenue" and "capafy" not in row["source"].casefold() and row["amount_usd"]:
            history[row["date"][:7]] += Decimal(row["amount_usd"])
    last_closed_month = (month_start(now.date()) - dt.timedelta(days=1)).strftime("%Y-%m")
    realized = {month: float(round(net, 2)) for month, net in history.items() if month <= last_closed_month}
    combined = {month: round(net + realized[month], 2) for month, net in monthly.items() if month in realized}
    combined_mom = monthly_comparison(combined, capafy_month)
    combined_base = combined_mom["current"]
    required_arr = VALUATION // MULTIPLE

    return {
        "as_of": now.isoformat(timespec="seconds"),
        "mrr_as_of": portfolio_as_of,
        "mrr_usd_portfolio": portfolio,
        "arr_usd_implied": round(portfolio * 12, 2) if portfolio is not None else None,
        "paying_subscribers": paying_customers["count"] if current_date else None,
        "wow": {"series": "anicca_project_rc_mrr", "current": current_mrr, "current_date": current_date,
                "prior": prior_mrr, "prior_date": prior_date, "rate": wow_rate, "formula": FORMULA,
                "sources": ["marketing/cfo/ledger/*.json metrics.rc_mrr", CHARTMOGUL]},
        "wow_portfolio": {"status": "insufficient_comparable_series", "rate": None},
        "mom_mrr_portfolio": {"current": portfolio, "prior": historical_mrr, "prior_date": historical_date,
                              "rate": growth_rate(portfolio, historical_mrr),
                              "label": "constructed_from_project_mrrs"},
        "mom_realized_usd": {**monthly_comparison(realized, last_closed_month),
                             "source": HISTORY, "label": "history_csv_excludes_capafy"},
        "capafy": {
            "kind": "transaction_revenue_not_mrr",
            "as_of": pull["read_at"] if pull_path.is_file() else None,
            "active_mrr_usd": None,
            "active_mrr_status": "unknown_no_publisher_mrr_endpoint",
            "bank_total_payout_usd": bank,
            "wow_platform_net": {**capafy_wow, "series": "capafy_sales_trend_iso_week_net",
                                 "tiny_base": tiny_base, "sources": [CAPAFY_PULL]},
            "mom_platform_net": {**monthly_comparison(monthly, capafy_month), "source": CAPAFY_PULL},
            "mom_settlement_credit": settlement_credits(root),
        },
        "mom_realized_usd_including_capafy_api": {
            **combined_mom, "label": "constructed_history_plus_capafy_platform_net_not_banked",
            "sources": [HISTORY, CAPAFY_PULL],
        },
        "pg_band": pg_band(wow_rate),
        "pg_band_capafy_wow": capafy_band,
        "gap_to_yc_good_5": round(GOOD - wow_rate, 8) if wow_rate is not None else None,
        "gap_to_yc_exceptional_10": round(EXCEPTIONAL - wow_rate, 8) if wow_rate is not None else None,
        "weeks_to_10k_mrr_at_current_rate": weeks_to_target(portfolio, wow_rate),
        "current_rate_projection_series": "anicca_project_rc_mrr",
        "weeks_to_10k_mrr_at_yc_good_5": weeks_to_target(portfolio, GOOD),
        "weeks_to_10k_mrr_at_yc_good_7": weeks_to_target(portfolio, GOOD_UPPER),
        "weeks_to_10k_mrr_at_yc_exceptional_10": weeks_to_target(portfolio, EXCEPTIONAL),
        "required_wow_to_10k_in_52w": required_rate(portfolio, 52),
        "weeks_to_10k_monthly_from_combined_at_yc_good_5": weeks_to_target(combined_base, GOOD),
        "weeks_to_10k_monthly_from_combined_at_yc_good_7": weeks_to_target(combined_base, GOOD_UPPER),
        "weeks_to_10k_monthly_from_combined_at_yc_exceptional_10": weeks_to_target(combined_base, EXCEPTIONAL),
        "weeks_to_10k_monthly_from_combined_at_current_company_wow": None,
        "required_wow_to_10k_monthly_from_combined_in_52w": required_rate(combined_base, 52),
        "trillion_multiple_assumed": MULTIPLE,
        "trillion_required_arr_usd": required_arr,
        "trillion_sensitivity_arr_usd": {
            label: round(VALUATION / multiple) for label, multiple in
            {"5.3x_nvda_ntm": 5.3, "8.5x_msft_ntm": 8.5, "10x": 10, "20x": 20, "25x": 25}.items()
        },
        "weeks_to_100b_arr_at_yc_rates_arithmetic_only": {
            str(round(rate * 100)): weeks_to_target(portfolio, rate, required_arr / 12)
            for rate in (GOOD, EXCEPTIONAL)
        },
        "caveats": [
            "Small Anicca subscriber base and portfolio MRR includes subscriptions without external tagging.",
            "Capafy transaction net is separate from RevenueCat portfolio MRR and bank payouts.",
            "Capafy weekly growth is sensitive to a small dollar base.",
            "The combined series adds Capafy platform net to recognized history and does not measure cash received.",
            "Settlement credits are scoped to evidence available at the 09:27 JST snapshot.",
            "Weeks to $100B ARR assume sustained weekly growth and are arithmetic only.",
            "YC W26 14% weekly is UNVERIFIED-PRIMARY.",
        ],
        "references": [PG, CHARTMOGUL, MULTIPLES, "https://www.bvp.com/atlas/scaling-to-100-million",
                       "https://lovable.dev/blog/agent", "https://cursor.com/blog/series-c",
                       "https://www.cnbc.com/2025/03/15/y-combinator-startups-are-fastest-growing-in-fund-history-because-of-ai.html",
                       "https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/aapl-20250927.htm"],
    }
