"""Offline CLI for historical acquisition planning and mock-run inspection."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from pipeline.historical_acquisition import (
    MockResponse,
    MockTransport,
    build_tasks,
    run_mock_job,
    validate_job,
    verify_pinned_manifest,
    verify_raw_artifact,
)


def main() -> None:
    parser = argparse.ArgumentParser(prog="historical-acquisition")
    commands = parser.add_subparsers(dest="command", required=True)
    validate_inputs = commands.add_parser(
        "validate-inputs", help="verify a versioned input manifest"
    )
    validate_inputs.add_argument("--manifest", type=Path, required=True)
    validate_inputs.add_argument("--repo", type=Path, required=True)
    map_plan = commands.add_parser("map-plan", help="map plan references to blocked tasks; offline")
    map_plan.add_argument("--csv", type=Path, required=True)
    map_plan.add_argument("--plan-id", required=True)
    map_plan.add_argument("--plan-version", required=True)
    map_plan.add_argument("--output", type=Path, required=True)
    inspect = commands.add_parser("inspect", help="inspect job/checkpoint state")
    inspect.add_argument("--job", type=Path, required=True)
    attempts = commands.add_parser("attempts", help="print append-only attempt events")
    attempts.add_argument("--job", type=Path, required=True)
    raw = commands.add_parser("verify-raw", help="verify a saved raw artifact hash")
    raw.add_argument("--job", type=Path, required=True)
    raw.add_argument("--path", required=True)
    raw.add_argument("--sha256", required=True)
    dry = commands.add_parser(
        "dry-run", help="show eligible task count; makes no requests or writes"
    )
    dry.add_argument("--job", type=Path, required=True)
    mock = commands.add_parser(
        "mock-run", help="run only a synthetic response fixture; never external"
    )
    mock.add_argument("--job", type=Path, required=True)
    mock.add_argument("--responses", type=Path, required=True)
    mock.add_argument(
        "--terms-status", choices=["permitted", "unknown", "restricted"], default="unknown"
    )

    args = parser.parse_args()
    if args.command == "validate-inputs":
        manifest = json.loads(args.manifest.read_text())
        errors = verify_pinned_manifest(manifest, args.repo, args.manifest.parent.parent)
        print(json.dumps({"status": "PASS" if not errors else "FAIL", "errors": errors}, indent=2))
        raise SystemExit(0 if not errors else 2)
    if args.command == "map-plan":
        with args.csv.open(newline="", encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream))
        tasks = build_tasks(rows, args.plan_id, args.plan_version)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(tasks, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        )
        print(
            json.dumps(
                {"plan_references": len(rows), "tasks": len(tasks), "external_requests": 0},
                indent=2,
            )
        )
        return
    if args.command == "attempts":
        path = args.job / "attempts.jsonl"
        print(path.read_text() if path.exists() else "")
        return
    if args.command == "verify-raw":
        valid = verify_raw_artifact(args.job, args.path, args.sha256)
        print(json.dumps({"valid": valid}))
        raise SystemExit(0 if valid else 2)
    job, checkpoint = validate_job(args.job)
    if args.command in {"inspect", "dry-run"}:
        states = {}
        for task in job["tasks"]:
            states[task["state"]] = states.get(task["state"], 0) + 1
        payload = {
            "run_id": job["run_id"],
            "checkpoint_state": checkpoint["state"],
            "task_states": states,
            "completed": len(checkpoint["completed_task_ids"]),
        }
        if args.command == "dry-run":
            payload["eligible_tasks"] = states.get("ready", 0)
            payload["external_requests"] = 0
            payload["writes"] = False
        print(json.dumps(payload, indent=2))
        return
    responses = json.loads(args.responses.read_text())
    transport = MockTransport(
        [
            MockResponse(
                item["status"],
                item.get("headers", {}),
                item.get("body", "").encode(),
                item.get("final_url"),
            )
            for item in responses
        ]
    )
    result = run_mock_job(args.job, transport, terms_status=args.terms_status)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
