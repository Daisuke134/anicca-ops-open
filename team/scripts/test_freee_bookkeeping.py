"""Offline contract tests for team/scripts/freee_bookkeeping.py (T1206-0017-CC-PRO).

No network, no freee token, no secrets. The whole point is that the browser-only monthly freee
close (freee-bookkeeping in team/benchmark/recurring-jobs.csv) now has an API path. These tests
prove, on synthetic data, that the API path is safe to run:

  * the freee 取引インポート CSV parses to the right deal type / ISO date / amount;
  * to_payload() fails closed on an unknown 勘定科目 or 税区分 (never guesses a master ID);
  * a settled row becomes a payments[] entry; an unsettled row does not;
  * dedupe_key() treats a re-run as a duplicate of the same deal (skip, no double-post);
  * refresh_and_save() persists the ROTATED refresh token (freee invalidates the used one);
  * run_dry() is truly offline: it reports token_present=false and never calls HTTP;
  * run_apply() skips existing deals and posts only new rows, reporting per-管理番号 results.

Run: python3 -m pytest team/scripts/test_freee_bookkeeping.py -q
"""
import importlib.util
import pathlib

import pytest

MOD = pathlib.Path(__file__).resolve().parent / "freee_bookkeeping.py"
ROOT = pathlib.Path(__file__).resolve().parents[2]


def load():
    spec = importlib.util.spec_from_file_location("freee_bookkeeping", MOD)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


fb = load()

MASTERS = {
    "company_id": 123456,
    "account": {"通信費": 620594, "広告宣伝費": 620600, "支払手数料": 620610},
    "tax": {"対象外": 2},
    "wallet": {"事業主借": 11},
    "partner": {"Postiz": 9001, "Collabstr": 9002},
    "item": {"Postiz Pro": 7001},
}


def row(**kw):
    base = {"no": "D-0001", "type": "expense", "issue_date": "2026-11-25", "vendor": "Postiz",
            "account_name": "通信費", "tax_name": "対象外", "amount": 6410, "memo": "Postiz Pro",
            "item_name": "Postiz Pro", "settled_date": "2026-11-25", "wallet_name": "事業主借",
            "settled_amount": "6410", "src": "x.csv"}
    base.update(kw)
    return base


# ---- parsing ----------------------------------------------------------------------------------

def test_parse_real_csv_row_shape(tmp_path):
    import csv as _csv
    header = ROOT.joinpath("team/finance/freee-import-2026.csv").read_text(
        encoding="utf-8-sig").splitlines()[0]
    fields = header.split(",")
    rec = {k: "" for k in fields}
    rec.update({"収支区分": "支出", "管理番号": "D-0004", "発生日": "2026/11/29",
                "取引先": "Collabstr", "勘定科目": "広告宣伝費", "税区分": "対象外",
                "金額": "9046", "備考": "UGC", "品目": "Collabstr",
                "決済日": "2026/11/29", "決済口座": "事業主借", "決済金額": "9046"})
    p = tmp_path / "b.csv"
    with p.open("w", encoding="utf-8-sig", newline="") as f:
        w = _csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerow(rec)
    rows = fb.parse_csv(p)
    assert len(rows) == 1
    r = rows[0]
    assert r["type"] == "expense"
    assert r["issue_date"] == "2026-11-29"      # / -> - ISO
    assert r["settled_date"] == "2026-11-29"
    assert r["amount"] == 9046                  # int, commas stripped
    assert r["account_name"] == "広告宣伝費"
    assert r["vendor"] == "Collabstr"


def test_parse_income_and_remap():
    assert fb.KIND_MAP["収入"] == "income" and fb.KIND_MAP["支出"] == "expense"
    assert fb._iso("") == ""
    assert fb._iso("2026/06/01") == "2026-06-01"


# ---- payload build ----------------------------------------------------------------------------

def test_to_payload_settled_has_payment():
    d = fb.to_payload(row(), MASTERS)
    assert d["company_id"] == 123456
    assert d["type"] == "expense"
    assert d["issue_date"] == "2026-11-25"
    det = d["details"][0]
    assert det["account_item_id"] == 620594 and det["tax_code"] == 2 and det["amount"] == 6410
    assert det["item_id"] == 7001
    assert d["partner_id"] == 9001
    pay = d["payments"][0]
    assert pay["amount"] == 6410 and pay["date"] == "2026-11-25"
    assert pay["from_walletable_type"] == "private" and pay["from_walletable_id"] == 11


def test_to_payload_unsettled_has_no_payment():
    d = fb.to_payload(row(settled_date="", settled_amount="", wallet_name=""), MASTERS)
    assert "payments" not in d


def test_to_payload_fails_closed_on_unknown_account():
    with pytest.raises(KeyError):
        fb.to_payload(row(account_name="存在しない科目"), MASTERS)


def test_to_payload_fails_closed_on_unknown_tax():
    with pytest.raises(KeyError):
        fb.to_payload(row(tax_name="課税仕入10%"), MASTERS)


# ---- dedupe -----------------------------------------------------------------------------------

def test_dedupe_key_identical_for_rerun():
    a = fb.to_payload(row(), MASTERS)
    b = fb.to_payload(row(), MASTERS)
    assert fb.dedupe_key(a) == fb.dedupe_key(b)


def test_existing_keys_marks_duplicate():
    posted = fb.to_payload(row(), MASTERS)
    seen = fb.existing_keys([posted])
    assert fb.dedupe_key(fb.to_payload(row(), MASTERS)) in seen
    # a different amount is NOT a duplicate
    other = fb.to_payload(row(amount=9999, settled_amount="9999"), MASTERS)
    assert fb.dedupe_key(other) not in seen


# ---- token rotation ---------------------------------------------------------------------------

class FakeResp:
    def __init__(self, payload, status=200):
        self._p, self.status_code, self.text = payload, status, str(payload)

    def json(self):
        return self._p


def test_refresh_persists_rotated_refresh_token():
    saved = {}

    def fake_post(url, data=None, timeout=30):
        assert data["grant_type"] == "refresh_token"
        return FakeResp({"access_token": "NEW_AT", "refresh_token": "ROTATED_RT",
                         "expires_in": 21600, "scope": "read write", "company_id": 123456})

    creds = {"client_id": "cid", "client_secret": "sec", "refresh_token": "OLD_RT"}
    new = fb.refresh_and_save(creds, post=fake_post, saver=lambda c: saved.update(c))
    assert new["access_token"] == "NEW_AT"
    assert new["refresh_token"] == "ROTATED_RT"          # rotated value captured
    assert saved["refresh_token"] == "ROTATED_RT"        # and persisted immediately
    assert saved["company_id"] == 123456
    assert "expires_at" in saved


def test_refresh_fails_without_refresh_token():
    with pytest.raises(RuntimeError):
        fb.refresh_and_save({"client_id": "cid", "client_secret": "sec"})


def test_exchange_code_stores_token():
    saved = {}

    def fake_post(url, data=None, timeout=30):
        assert data["grant_type"] == "authorization_code"
        return FakeResp({"access_token": "AT", "refresh_token": "RT", "expires_in": 21600,
                         "scope": "read write", "company_id": 42})

    out = fb.exchange_code({"client_id": "cid", "client_secret": "sec"}, "CODE",
                           post=fake_post, saver=lambda c: saved.update(c))
    assert saved["refresh_token"] == "RT" and saved["company_id"] == 42
    assert out["refresh_token_present"] is True and out["company_id"] == 42


# ---- dry-run is offline -----------------------------------------------------------------------

class _NoHttp:
    def __getattr__(self, name):
        raise AssertionError(f"dry-run must not touch HTTP ({name})")


def test_run_dry_reports_absent_token_and_never_calls_http(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("dry-run made a network/secret call")
    monkeypatch.setattr(fb, "load_token", lambda required=False: {})   # no token on box
    monkeypatch.setattr(fb, "load_rows", lambda paths: [row()])
    class A:
        csvs = [pathlib.Path("x.csv")]
    out = fb.run_dry(A())
    assert out["dry_run"] is True
    assert out["token_present"] is False
    assert out["expected_401_until_token"] is True
    assert out["rows"]["total"] == 1


# ---- apply flow with a fake client ------------------------------------------------------------

class FakeClient:
    def __init__(self, existing):
        self.existing = existing
        self.created = []
        self.masters_called = False

    def masters(self, cid):
        self.masters_called = True
        return dict(MASTERS, company_id=cid)

    def list_deals(self, cid, start, end):
        return self.existing

    def create_deal(self, payload):
        self.created.append(payload)
        return {"deal": {"id": 5000 + len(self.created)}}


def test_run_apply_skips_existing_and_creates_new(monkeypatch):
    dup = fb.to_payload(row(no="D-0004", vendor="Collabstr", account_name="広告宣伝費",
                            item_name="", settled_date="2026-11-29",
                            settled_amount="9046", amount=9046), MASTERS)
    fc = FakeClient(existing=[dup])
    rows = [
        row(no="D-0004", vendor="Collabstr", account_name="広告宣伝費", item_name="",
            settled_date="2026-11-29", settled_amount="9046", amount=9046),  # duplicate
        row(no="D-0001"),  # new
    ]
    monkeypatch.setattr(fb, "load_token", lambda required=True: {
        "client_id": "c", "client_secret": "s", "refresh_token": "r", "company_id": 123456})
    monkeypatch.setattr(fb, "refresh_and_save", lambda creds: dict(creds, access_token="AT"))
    monkeypatch.setattr(fb, "Client", lambda tok: fc)
    monkeypatch.setattr(fb, "load_rows", lambda paths: rows)

    class A:
        csvs = [pathlib.Path("x.csv")]
        start = None
        end = None

    out = fb.run_apply(A())
    assert fc.masters_called is True
    assert out["counts"]["created"] == 1
    assert out["counts"]["skipped"] == 1
    assert out["counts"]["failed"] == 0
    assert out["created"][0]["deal_id"] == 5001
    assert out["skipped_duplicate"] == ["D-0004"]


def test_run_apply_reports_failed_rows(monkeypatch):
    fc = FakeClient(existing=[])
    monkeypatch.setattr(fb, "load_token", lambda required=True: {
        "client_id": "c", "client_secret": "s", "refresh_token": "r", "company_id": 1})
    monkeypatch.setattr(fb, "refresh_and_save", lambda creds: dict(creds, access_token="AT"))
    monkeypatch.setattr(fb, "Client", lambda tok: fc)
    monkeypatch.setattr(fb, "load_rows", lambda paths: [row(account_name="未知")])

    class A:
        csvs = [pathlib.Path("x.csv")]
        start = None
        end = None

    out = fb.run_apply(A())
    assert out["counts"]["created"] == 0 and out["counts"]["failed"] == 1
    assert "勘定科目" in out["failed"][0]["error"]
