"""SANHITA scaffold demo — the five beats, in the terminal.

    python demo.py            # Compile · Catch · Delta(stub) · Refuse · Verify
    python demo.py --tamper   # additionally: edit a historical ledger record,
                              # watch chain verification fail loudly

Deterministic: all dates come from data/firm.json (as_of), all data is synthetic.
"""

import json
import sys
from pathlib import Path

# Windows consoles often default to cp1252; the demo prints ₹, →, ✓.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from sanhita.ledger import Ledger
from sanhita.runtime import (load_firm, load_ops, load_proposals, load_registry,
                             run_all)

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"


def hr(title=""):
    print("\n" + "=" * 78)
    if title:
        print(title)
        print("=" * 78)


def main(tamper: bool = False):
    OUT.mkdir(exist_ok=True)
    ledger = Ledger(OUT / "ledger.jsonl")
    ledger.reset()  # deterministic demo run

    registry = load_registry(ROOT / "registry" / "obligations.json")
    proposals = load_proposals(ROOT / "registry" / "proposals.json")
    clients = load_ops(ROOT / "data" / "synthetic_ops.csv")
    firm = load_firm(ROOT / "data" / "firm.json")

    # ---- Beat 1 · COMPILE ---------------------------------------------------
    hr("BEAT 1 · COMPILE — circular text → obligation registry")
    print(f'Corpus: SEBI Master Circular for Stock Brokers (Jun 17, 2025) · as-of {firm["as_of"]}')
    for o in registry:
        ledger.record("OBLIGATION_ACTIVATED", o["id"], "human:compliance-officer",
                      f'{o["title"]} [v{o["version"]}]',
                      confidence=o["compilation"]["confidence"],
                      payload={"citation": o["source"]["section"]})
        print(f'  {o["id"]}  {o["title"]}')
        print(f'          └─ cites: {o["source"]["section"]}')
    print(f"\n{len(registry)} obligations active — every one clickable back to its clause.")

    # ---- Beats 2 · CATCH ----------------------------------------------------
    hr("BEAT 2 · CATCH — obligations run as checks; failures become remediation")
    results, evidence, tasks = run_all(registry, clients, firm, ledger)
    for r in results:
        mark = "PASS" if r["passed"] else "FAIL"
        print(f'  [{mark}] {r["obligation_id"]} · {r["subject"]}: {r["detail"]}')
    (OUT / "evidence.jsonl").write_text(
        "\n".join(json.dumps(e, ensure_ascii=False) for e in evidence), encoding="utf-8")
    print(f"\n{len(evidence)} evidence records → out/evidence.jsonl")
    if tasks:
        print(f"{len(tasks)} remediation task(s) opened:")
        for t in tasks:
            print(f'  → {t["obligation_id"]} · {t["subject"]} · due {t["due"]} · {t["action"]}')

    # ---- Beat 3 · DELTA (stub) ----------------------------------------------
    hr("BEAT 3 · DELTA — regulatory change as a redline (prototype round, W4)")
    print("  Planned demo: SEBI (Stock Brokers) Regulations 1992 → 2026 transition +")
    print("  Apr 2025 margin-timelines amendment (CIR/2025/57), diffed against this")
    print("  registry into an obligation-level redline for one-click officer approval.")

    # ---- Beat 4 · REFUSE ----------------------------------------------------
    hr("BEAT 4 · REFUSE — low-confidence compilation waits for a human")
    for p in proposals:
        ledger.record("COMPILE_PROPOSED", p["id"], "agent",
                      f'{p["title"]} — QUEUED, not activated',
                      confidence=p["compilation"]["confidence"],
                      payload={"review_note": p["compilation"]["review"]["note"]})
        print(f'  {p["id"]}  {p["title"]}')
        print(f'          confidence {p["compilation"]["confidence"]:.2f} < 0.85 floor')
        print(f'          └─ {p["compilation"]["review"]["note"]}')
    print("\n  The agent never activates a rule on its own. The pause is the product")
    print("  (and under SEBI Reg 18-DA, the only legal posture).")

    # ---- Beat 5 · VERIFY ----------------------------------------------------
    hr("BEAT 5 · VERIFY — the ledger proves itself")
    ok, broken = ledger.verify()
    n = len(ledger._entries())
    print(f"  Chain verification over {n} records: {'INTACT ✓' if ok else f'BROKEN at seq {broken}'}")

    if tamper:
        print("\n  … now tampering with historical record seq 3 (editing its detail field) …")
        ledger.tamper_for_demo(3, "nothing to see here")
        ok, broken = ledger.verify()
        print(f"  Chain verification: {'INTACT ✓' if ok else f'BROKEN at seq {broken} ✗'}")
        print("  Tamper-EVIDENT: history cannot be silently rewritten.")

    hr()
    print("SANHITA: circular at 10:00, operational control at 10:05 — every step attributable.")


if __name__ == "__main__":
    main(tamper="--tamper" in sys.argv)
