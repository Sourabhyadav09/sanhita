# SANHITA — The Compliance Compiler

**From regulatory text to operational action — compiled, human-approved, tamper-evident.**

Entry for the **SEBI Securities Market TechSprint @ GFF 2026 · Problem Statement 2: Agentic Compliance**.

SEBI's regulatory framework lives as human-readable text; compliance systems need machine-actionable
rules. SANHITA (संहिता — a codified compilation of law) closes that gap with a **compiler, not a chatbot**:
it ingests SEBI circulars and compiles them into a living **obligation registry** — every obligation a
typed, clause-cited, machine-executable object that runs as an automated check against the
intermediary's operational data, emits evidence records, and opens deadline-tracked remediation
tasks when it fails. Every extraction, approval, check, and remediation lands on a SHA-256
hash-chained audit ledger.

> Chatbots compress reading time. SANHITA compresses **time-to-control** — and proves it on a ledger.

## Status: idea-round scaffold

This repo demonstrates the core loop end-to-end on a hand-compiled reference registry
(the gold set the LLM compiler will be evaluated against in the prototype round):

```
python demo.py            # compile → check → evidence → remediation → ledger verify
python demo.py --tamper   # edit a historical ledger record → watch verification fail
```

No dependencies beyond the Python 3.10+ standard library. The LLM compiler stage
(`sanhita/compiler.py`) activates when `ANTHROPIC_API_KEY` is set; without it, the demo runs
on the human-compiled registry — which is exactly the maker-checker posture anyway.

## What's here

| Path | What it is |
|---|---|
| `schema/obligation.schema.json` | The Obligation object — the compilation target |
| `registry/obligations.json` | 4 obligations hand-compiled from the **SEBI Master Circular for Stock Brokers (Jun 17, 2025, SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/90)** |
| `sanhita/ledger.py` | Append-only SHA-256 hash-chained audit ledger (verify + tamper detection) |
| `sanhita/runtime.py` | Rules runtime: runs each obligation as a check over ops data → evidence records + remediation tasks |
| `sanhita/compiler.py` | LLM compiler stage (Claude structured outputs; clause → Obligation proposal with citation + confidence) |
| `prompts/compiler_prompt.md` | The compilation prompt + confidence-gating policy |
| `data/synthetic_ops.csv`, `data/firm.json` | Synthetic broker operational data (no real client data anywhere) |
| `demo.py` | The five beats: Compile · Catch · Delta (stub) · Refuse · Verify |

## Architecture (six stages, one thread of accountability)

1. **Reader** — ingests SEBI circulars (PDF/HTML), segments into clauses.
2. **Compiler** — LLM structured outputs extract Obligation objects `{source clause, applicable
   entity, trigger, deadline, evidence required, escalation}` with citation + confidence.
   Low confidence → human maker-checker queue. **Nothing activates itself.**
3. **Obligation Registry + Delta Engine** — versioned store; new/amended circulars are diffed
   into obligation-level redlines for one-click officer approval.
4. **Runtime** — each approved obligation runs as a scheduled/event-triggered check against
   operational data; results emit evidence records; gaps open remediation tasks.
5. **SANHITA Ledger** — SHA-256 hash chain over every event; tamper-evident, live-verifiable.
6. **Dashboards** — compliance-officer view + regulator attestation view: RegTech and SupTech
   from the same artifact.

## Why the accountability design is load-bearing

Under SEBI's February 2025 amendments (Reg 18-DA and the parallel Intermediaries Regulations
amendment), a regulated entity is **solely responsible** for the outputs of any AI tool it uses —
including compliance AI procured from vendors. SEBI's June 2025 consultation on responsible
AI/ML requires explainability, five-year input/output records, and human accountability.
SANHITA's maker-checker gate + hash-chained ledger + shipped AI-governance file (model card,
accuracy reports, I/O logs, sign-off records) is built for exactly this regime.

## Prototype roadmap (Jul 13 → Aug 21)

W1 corpus prep + 100-clause labeled eval set · W2 LLM compiler + maker-checker inbox (precision/
recall reported) · W3 runtime + evidence + ledger UI · W4 Delta Engine (1992→2026 Stock Brokers
Regulations transition + Apr 2025 margin-timelines circular) + attestation view · W5 demo video.

---
*Built on SEBI's public regulatory corpus and synthetic data only. Not affiliated with SEBI.*
