"""SANHITA Compiler — the LLM stage: SEBI clause in, Obligation proposal out.

Every output is a PROPOSAL: it carries the source clause citation and a
confidence score, lands in registry/proposals.json with status 'proposed',
and runs only after a human approves it in the maker-checker inbox. Below
CONFIDENCE_FLOOR the compiler itself refuses to recommend activation.

The scaffold keeps this stage thin; the prototype round adds the clause
segmenter, per-corpus eval harness (precision/recall on a hand-labeled set)
and the Delta Engine that diffs amended circulars against the registry.
Requires ANTHROPIC_API_KEY; without it, the demo runs on the human-compiled
gold registry — which is the correct maker-checker posture anyway.
"""

import json
import os
from pathlib import Path

CONFIDENCE_FLOOR = 0.85
ROOT = Path(__file__).resolve().parent.parent
PROMPT = (ROOT / "prompts" / "compiler_prompt.md").read_text(encoding="utf-8")
SCHEMA = json.loads((ROOT / "schema" / "obligation.schema.json").read_text(encoding="utf-8"))


def compile_clause(clause_text: str, source_document: str, source_section: str) -> dict | None:
    """One clause → one Obligation proposal (or None without an API key)."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    import anthropic  # deliberate lazy import: stdlib-only core

    client = anthropic.Anthropic()
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=2048,
        system=PROMPT,
        messages=[{
            "role": "user",
            "content": json.dumps({
                "clause_text": clause_text,
                "source_document": source_document,
                "source_section": source_section,
                "output_json_schema": SCHEMA,
            }, ensure_ascii=False),
        }],
    )
    proposal = json.loads(response.content[0].text)
    proposal["status"] = "proposed"
    proposal["compilation"]["compiled_by"] = "llm"
    proposal["compilation"]["review"] = {
        "status": "pending", "reviewer": None, "reviewed_at": None,
        "note": ("Auto-queued: confidence below activation floor"
                 if proposal["compilation"]["confidence"] < CONFIDENCE_FLOOR
                 else "Awaiting maker-checker approval"),
    }
    return proposal
