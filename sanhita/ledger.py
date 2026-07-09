"""SANHITA Ledger — append-only, SHA-256 hash-chained audit trail.

Every compilation proposal, human approval, check run, evidence record and
remediation event is written here. Each record embeds the full SHA-256 of the
previous record, so editing any historical entry breaks chain verification.
Provenance is provable, not promised — which is what SEBI's AI-accountability
regime (Reg 18-DA, Feb 2025; five-year I/O records, Jun 2025 consultation)
actually requires of any AI tool an intermediary adopts.
"""

import hashlib
import json
from datetime import datetime
from pathlib import Path

GENESIS = "GENESIS"


class Ledger:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    # -- internals ----------------------------------------------------------
    def _entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        with open(self.path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def _last_hash(self) -> str:
        entries = self._entries()
        return entries[-1]["hash"] if entries else GENESIS

    @staticmethod
    def _digest(body: dict) -> str:
        return hashlib.sha256(
            json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()

    # -- API ----------------------------------------------------------------
    def record(self, event_type: str, obligation_id: str | None, actor: str,
               detail: str, confidence: float | None = None,
               payload: dict | None = None) -> dict:
        """actor: 'agent' | 'human:<name>' | 'system'"""
        entry = {
            "seq": len(self._entries()) + 1,
            "ts": datetime.now().isoformat(timespec="seconds"),
            "event_type": event_type,
            "obligation_id": obligation_id,
            "actor": actor,
            "detail": detail,
            "confidence": confidence,
            "payload": payload or {},
            "prev_hash": self._last_hash(),
        }
        entry["hash"] = self._digest(entry)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def verify(self) -> tuple[bool, int]:
        """Recompute the full chain. Returns (intact, first_broken_seq or -1)."""
        prev = GENESIS
        for e in self._entries():
            body = {k: v for k, v in e.items() if k != "hash"}
            if body.get("prev_hash") != prev:
                return False, e["seq"]
            if self._digest(body) != e["hash"]:
                return False, e["seq"]
            prev = e["hash"]
        return True, -1

    def tamper_for_demo(self, seq: int, new_detail: str) -> None:
        """Deliberately edit a historical record IN PLACE (demo only) so
        verify() can be shown failing loudly."""
        entries = self._entries()
        for e in entries:
            if e["seq"] == seq:
                e["detail"] = new_detail  # hash NOT recomputed — that's the point
        with open(self.path, "w", encoding="utf-8") as f:
            for e in entries:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")

    def reset(self) -> None:
        if self.path.exists():
            self.path.unlink()
