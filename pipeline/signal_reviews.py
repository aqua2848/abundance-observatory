"""Append a human review, correction or retraction event without rewriting signals."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]


def append_review(
    signal_id: str,
    *,
    event_type: str,
    decision: str,
    reviewer: str,
    notes: str,
    supersedes_signal_id: str | None = None,
    reviewed_at: str | None = None,
) -> tuple[dict, bool]:
    history_path = ROOT / "data/signals/history.json"
    review_path = ROOT / "data/signals/reviews.json"
    history = json.loads(history_path.read_text(encoding="utf-8"))
    if signal_id not in {item["signal_id"] for item in history["signals"]}:
        raise ValueError(f"unknown signal_id: {signal_id}")
    if supersedes_signal_id and supersedes_signal_id not in {
        item["signal_id"] for item in history["signals"]
    }:
        raise ValueError(f"unknown superseding signal_id: {supersedes_signal_id}")
    if event_type == "review" and decision not in {"reviewed", "dismissed"}:
        raise ValueError("review events require decision reviewed or dismissed")
    if event_type == "correction" and (decision != "corrected" or supersedes_signal_id is None):
        raise ValueError("correction events require decision corrected and a superseding signal")
    if event_type == "retraction" and decision != "retracted":
        raise ValueError("retraction events require decision retracted")
    timestamp = reviewed_at or datetime.now(UTC).isoformat(timespec="seconds").replace(
        "+00:00", "Z"
    )
    identity = {
        "signal_id": signal_id,
        "event_type": event_type,
        "decision": decision,
        "reviewer": reviewer,
        "notes": notes,
        "supersedes_signal_id": supersedes_signal_id,
    }
    digest = hashlib.sha256(
        json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()[:24]
    event = {"event_id": f"rev_{digest}", **identity, "reviewed_at": timestamp}
    payload = (
        json.loads(review_path.read_text(encoding="utf-8"))
        if review_path.exists()
        else {"schema_version": "1.0.0", "events": []}
    )
    known = {item["event_id"] for item in payload["events"]}
    if event["event_id"] in known:
        return event, False
    payload["events"].append(event)
    schema = json.loads((ROOT / "schemas/signal-reviews.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(payload)
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{review_path.name}.", dir=review_path.parent
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(rendered)
        os.replace(temporary_name, review_path)
    finally:
        Path(temporary_name).unlink(missing_ok=True)
    return event, True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("signal_id")
    parser.add_argument(
        "--event-type", choices=["review", "correction", "retraction"], required=True
    )
    parser.add_argument(
        "--decision", choices=["reviewed", "dismissed", "corrected", "retracted"], required=True
    )
    parser.add_argument("--reviewer", required=True)
    parser.add_argument("--notes", required=True)
    parser.add_argument("--supersedes-signal-id")
    args = parser.parse_args()
    event, created = append_review(
        args.signal_id,
        event_type=args.event_type,
        decision=args.decision,
        reviewer=args.reviewer,
        notes=args.notes,
        supersedes_signal_id=args.supersedes_signal_id,
    )
    print(json.dumps({"created": created, "event": event}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
