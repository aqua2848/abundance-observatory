"""Read manual update reminders without implying that a check succeeded."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any


def load_registry(path: Path, as_of: date | None = None) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = payload.get("indicators")
    if not isinstance(rows, list):
        raise ValueError("manual update registry must contain an indicators list")
    today = as_of or date.today()
    seen: set[str] = set()
    result = []
    for item in rows:
        indicator_id = item.get("indicator_id")
        if not indicator_id or indicator_id in seen:
            raise ValueError(f"missing or duplicate indicator_id: {indicator_id}")
        seen.add(indicator_id)
        last_checked = date.fromisoformat(item["last_checked"])
        due = date.fromisoformat(item["next_check_due"])
        if due < last_checked:
            raise ValueError(f"due date precedes last check for {indicator_id}")
        result.append({**item, "overdue": due < today})
    return result
