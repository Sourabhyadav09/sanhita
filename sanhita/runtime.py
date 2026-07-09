"""SANHITA Runtime — runs each ACTIVE obligation in the registry as a check
against operational data. Every run emits evidence records; every failure
opens a deadline-tracked remediation task. The scaffold ships four builtin
checks matching the hand-compiled gold registry; the prototype round replaces
these with a declarative YAML rules DSL compiled from the same objects.
"""

import csv
import json
from datetime import date, datetime, timedelta
from pathlib import Path


# ---------------------------------------------------------------- data loading
def load_registry(path: Path) -> list[dict]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    return [o for o in doc["obligations"] if o["status"] == "active"]


def load_proposals(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["proposals"]


def load_ops(csv_path: Path) -> list[dict]:
    with open(csv_path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_firm(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _d(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


# ---------------------------------------------------------------- builtin checks
# Each check returns a list of result dicts:
# {subject, passed, detail, evidence: {…}}

def check_running_account_settlement(obl, clients, firm):
    as_of = _d(firm["as_of"])
    p = obl["deadline"]["params"]
    out = []
    for c in clients:
        if float(c["funds_balance_inr"]) <= 0:
            continue  # no client funds retained — nothing to settle
        max_days = (p["max_days_monthly"] if c["settlement_preference"] == "monthly"
                    else p["max_days_quarterly"])
        gap = (as_of - _d(c["last_settlement_date"])).days
        ok = gap <= max_days
        out.append({
            "subject": f'{c["client_code"]} {c["client_name"]}',
            "passed": ok,
            "detail": (f"last settled {gap}d ago (limit {max_days}d, "
                       f'{c["settlement_preference"]}), ₹{float(c["funds_balance_inr"]):,.0f} retained'),
            "evidence": {"last_settlement_date": c["last_settlement_date"],
                         "funds_balance_inr": float(c["funds_balance_inr"]),
                         "preference": c["settlement_preference"], "gap_days": gap},
        })
    return out


def check_upfront_margin(obl, clients, firm):
    ratio_floor = obl["deadline"]["params"]["min_collection_ratio"]
    out = []
    for c in clients:
        req, got = float(c["margin_required_inr"]), float(c["margin_collected_inr"])
        ok = req == 0 or (got / req) >= ratio_floor
        out.append({
            "subject": f'{c["client_code"]} {c["client_name"]}',
            "passed": ok,
            "detail": (f"margin collected ₹{got:,.0f} vs required ₹{req:,.0f}"
                       + ("" if ok else f" — SHORTFALL ₹{req - got:,.0f}")),
            "evidence": {"margin_required_inr": req, "margin_collected_inr": got},
        })
    return out


def check_internal_audit_submission(obl, clients, firm):
    deadline = _d(firm["half_year_end"]) + timedelta(
        days=obl["deadline"]["params"]["max_days_after_half_year_end"])
    submitted = _d(firm["internal_audit_submitted_on"])
    ok = submitted <= deadline
    return [{
        "subject": f'FIRM {firm["member_code"]}',
        "passed": ok,
        "detail": (f"HY-end {firm['half_year_end']} → deadline {deadline}; "
                   f"submitted {submitted} ({'on time' if ok else 'LATE'})"),
        "evidence": {"half_year_end": firm["half_year_end"],
                     "deadline": str(deadline),
                     "submitted_on": firm["internal_audit_submitted_on"]},
    }]


def check_balance_upload(obl, clients, firm):
    as_of = _d(firm["as_of"])
    gap = (as_of - _d(firm["last_balance_upload"])).days
    limit = obl["deadline"]["params"]["max_days_since_upload"]
    ok = gap <= limit
    return [{
        "subject": f'FIRM {firm["member_code"]}',
        "passed": ok,
        "detail": f"last upload {gap}d ago (limit {limit}d)",
        "evidence": {"last_balance_upload": firm["last_balance_upload"], "gap_days": gap},
    }]


BUILTINS = {
    "check_running_account_settlement": check_running_account_settlement,
    "check_upfront_margin": check_upfront_margin,
    "check_internal_audit_submission": check_internal_audit_submission,
    "check_balance_upload": check_balance_upload,
}


# ---------------------------------------------------------------- run loop
def run_all(registry, clients, firm, ledger):
    """Run every active obligation; return (results, evidence_records, remediation_tasks)."""
    results, evidence_records, tasks = [], [], []
    for obl in registry:
        fn = BUILTINS.get(obl["check"]["name"])
        if fn is None:
            continue
        check_results = fn(obl, clients, firm)
        ledger.record("CHECK_RUN", obl["id"], "system",
                      f'{obl["check"]["name"]} over {len(check_results)} subject(s)')
        for r in check_results:
            rec = {
                "obligation_id": obl["id"],
                "obligation_title": obl["title"],
                "source_citation": obl["source"]["section"],
                "subject": r["subject"],
                "passed": r["passed"],
                "detail": r["detail"],
                "evidence": r["evidence"],
                "evidence_required": obl["evidence_required"],
                "as_of": firm["as_of"],
            }
            evidence_records.append(rec)
            ledger.record("EVIDENCE_EMITTED", obl["id"], "system",
                          f'{r["subject"]}: {"PASS" if r["passed"] else "FAIL"} — {r["detail"]}',
                          payload=r["evidence"])
            if not r["passed"]:
                due = _d(firm["as_of"]) + timedelta(days=obl["escalation"]["sla_days"])
                task = {
                    "obligation_id": obl["id"],
                    "subject": r["subject"],
                    "action": obl["escalation"]["on_failure"],
                    "due": str(due),
                    "detail": r["detail"],
                }
                tasks.append(task)
                ledger.record("REMEDIATION_OPENED", obl["id"], "system",
                              f'{r["subject"]} — due {due}: {obl["escalation"]["on_failure"]}',
                              payload=task)
            results.append(rec)
    return results, evidence_records, tasks
