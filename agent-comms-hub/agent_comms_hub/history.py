from __future__ import annotations

import hashlib
import json
import time
import uuid
from pathlib import Path
from typing import Any


class MessageHistory:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.records: list[dict[str, Any]] = []
        self._last_hash = "GENESIS"
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            self.records.append(rec)
            self._last_hash = str(rec.get("record_hash", self._last_hash))

    def append(self, protocol: str, target: str, request: Any, response: Any, *, risk: str = "low", value: dict[str, Any] | None = None, approval: dict[str, Any] | None = None) -> dict[str, Any]:
        rec = {
            "id": str(uuid.uuid4()),
            "ts": time.time(),
            "protocol": protocol,
            "target": target,
            "risk": risk,
            "request": request,
            "response": response,
            "value": value or {},
            "approval": approval or {},
            "prev_hash": self._last_hash,
        }
        payload = json.dumps(rec, sort_keys=True, separators=(",", ":"))
        rec["record_hash"] = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        self.records.append(rec)
        self._last_hash = rec["record_hash"]
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
        return rec

    def all(self) -> list[dict[str, Any]]:
        return list(self.records)

    def verify_chain(self) -> bool:
        prev = "GENESIS"
        for rec in self.records:
            claimed = rec.get("record_hash")
            clone = dict(rec)
            clone.pop("record_hash", None)
            if clone.get("prev_hash") != prev:
                return False
            payload = json.dumps(clone, sort_keys=True, separators=(",", ":"))
            actual = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            if actual != claimed:
                return False
            prev = str(claimed)
        return True
