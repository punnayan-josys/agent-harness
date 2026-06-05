from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agent_harness.io import append_jsonl, read_json, utc_now, write_text
from agent_harness.validation import validate_project


def _next_failing_feature(features_payload: dict[str, Any]) -> dict[str, Any] | None:
    for feature in features_payload.get("features", []):
        if feature.get("status") == "failing":
            return feature
    return None


def create_worker_packet(target: Path, feature_id: str | None = None) -> Path:
    target = target.resolve()
    report = validate_project(target)
    if not report.passed:
        failed = [check.id for check in report.checks if not check.passed]
        raise RuntimeError(f"Harness validation failed before run: {', '.join(failed[:8])}")

    features_payload = read_json(target / "features.json")
    selected = None
    for feature in features_payload.get("features", []):
        if feature_id and feature.get("id") == feature_id:
            selected = feature
            break
    if selected is None and feature_id is None:
        selected = _next_failing_feature(features_payload)
    if selected is None:
        raise RuntimeError("No matching failing feature found.")

    packet_path = target / "work" / f"{selected['id']}-worker-packet.md"
    packet = f"""# Worker Task Packet

Generated: {utc_now()}

## Selected Feature

`{selected['id']}` - {selected['description']}

## Acceptance Criteria

{chr(10).join(f"- {item}" for item in selected.get("acceptance_criteria", []))}

## Verification Steps

{chr(10).join(f"- {item}" for item in selected.get("verification", []))}

## Required Protocol

1. Read `AGENTS.md`.
2. Run `scripts/init.sh`.
3. Run `scripts/verify.sh`.
4. Implement only this feature unless the user redirects.
5. Re-run verification.
6. Add evidence to `features.json` before marking the feature passing.
7. Append a completion event to `progress.jsonl`.
"""
    write_text(packet_path, packet)
    append_jsonl(
        target / "progress.jsonl",
        {
            "at": utc_now(),
            "event": "worker_packet_created",
            "feature_id": selected["id"],
            "packet": str(packet_path.relative_to(target)),
        },
    )
    return packet_path


def mark_feature(
    target: Path,
    feature_id: str,
    status: str,
    evidence: list[str],
) -> None:
    if status == "passing" and not evidence:
        raise ValueError("Passing features require evidence.")
    target = target.resolve()
    features_path = target / "features.json"
    payload = read_json(features_path)
    updated = False
    for feature in payload.get("features", []):
        if feature.get("id") == feature_id:
            feature["status"] = status
            feature["evidence"] = evidence
            updated = True
            break
    if not updated:
        raise KeyError(f"Unknown feature id: {feature_id}")
    features_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    append_jsonl(
        target / "progress.jsonl",
        {
            "at": utc_now(),
            "event": "feature_status_updated",
            "feature_id": feature_id,
            "status": status,
            "evidence": evidence,
        },
    )
