from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from agent_harness.bootstrap import REQUIRED_FILES
from agent_harness.io import read_json
from agent_harness.models import FEATURE_STATUSES, Check, ValidationReport


def _load_json_check(path: Path, check_id: str) -> tuple[Check, Any | None]:
    try:
        return Check(check_id, True, "JSON parsed successfully.", str(path)), read_json(path)
    except FileNotFoundError:
        return Check(check_id, False, "JSON file is missing.", str(path)), None
    except json.JSONDecodeError as exc:
        return Check(check_id, False, f"Invalid JSON: {exc}", str(path)), None


def validate_project(target: Path, run_verify: bool = False) -> ValidationReport:
    target = target.resolve()
    checks: list[Check] = []

    for required in REQUIRED_FILES:
        path = target / required
        checks.append(
            Check(
                id=f"file:{required}",
                passed=path.is_file(),
                message="Required file exists." if path.is_file() else "Required file is missing.",
                path=str(path),
            )
        )

    manifest_check, manifest = _load_json_check(target / ".harness/manifest.json", "json:manifest")
    checks.append(manifest_check)
    if isinstance(manifest, dict):
        required_from_manifest = manifest.get("harness", {}).get("required_files", [])
        checks.append(
            Check(
                id="manifest:required-files",
                passed=required_from_manifest == REQUIRED_FILES,
                message="Manifest required files match framework contract."
                if required_from_manifest == REQUIRED_FILES
                else "Manifest required files do not match framework contract.",
                path=str(target / ".harness/manifest.json"),
            )
        )

    features_check, features_payload = _load_json_check(target / "features.json", "json:features")
    checks.append(features_check)
    if isinstance(features_payload, dict):
        features = features_payload.get("features")
        checks.append(
            Check(
                id="features:list",
                passed=isinstance(features, list) and bool(features),
                message="Feature list is present." if isinstance(features, list) and bool(features) else "Feature list is missing or empty.",
                path=str(target / "features.json"),
            )
        )
        if isinstance(features, list):
            seen_ids: set[str] = set()
            for index, feature in enumerate(features, start=1):
                prefix = f"features:{index}"
                feature_id = feature.get("id") if isinstance(feature, dict) else None
                has_unique_id = isinstance(feature_id, str) and feature_id and feature_id not in seen_ids
                if isinstance(feature_id, str):
                    seen_ids.add(feature_id)
                checks.append(
                    Check(
                        id=f"{prefix}:id",
                        passed=has_unique_id,
                        message="Feature has a unique id." if has_unique_id else "Feature id is missing or duplicated.",
                        path=str(target / "features.json"),
                    )
                )
                if not isinstance(feature, dict):
                    checks.append(Check(f"{prefix}:shape", False, "Feature must be an object.", str(target / "features.json")))
                    continue
                criteria = feature.get("acceptance_criteria")
                verification = feature.get("verification")
                status = feature.get("status")
                evidence = feature.get("evidence", [])
                checks.append(
                    Check(
                        id=f"{prefix}:acceptance",
                        passed=isinstance(criteria, list) and bool(criteria),
                        message="Feature has acceptance criteria." if isinstance(criteria, list) and bool(criteria) else "Feature lacks acceptance criteria.",
                        path=str(target / "features.json"),
                    )
                )
                checks.append(
                    Check(
                        id=f"{prefix}:verification",
                        passed=isinstance(verification, list) and bool(verification),
                        message="Feature has verification steps." if isinstance(verification, list) and bool(verification) else "Feature lacks verification steps.",
                        path=str(target / "features.json"),
                    )
                )
                checks.append(
                    Check(
                        id=f"{prefix}:status",
                        passed=status in FEATURE_STATUSES,
                        message="Feature status is valid." if status in FEATURE_STATUSES else "Feature status is invalid.",
                        path=str(target / "features.json"),
                    )
                )
                passing_with_evidence = status != "passing" or (isinstance(evidence, list) and bool(evidence))
                checks.append(
                    Check(
                        id=f"{prefix}:evidence",
                        passed=passing_with_evidence,
                        message="Passing feature includes evidence." if status == "passing" else "Feature is not marked passing.",
                        path=str(target / "features.json"),
                    )
                )

    progress_path = target / "progress.jsonl"
    if progress_path.is_file():
        lines = [line for line in progress_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        checks.append(
            Check(
                id="progress:not-empty",
                passed=bool(lines),
                message="Progress log has at least one event." if lines else "Progress log is empty.",
                path=str(progress_path),
            )
        )
        for index, line in enumerate(lines, start=1):
            try:
                json.loads(line)
                passed = True
                message = "Progress event is valid JSON."
            except json.JSONDecodeError as exc:
                passed = False
                message = f"Invalid progress JSONL at line {index}: {exc}"
            checks.append(Check(f"progress:line:{index}", passed, message, str(progress_path)))

    for script_name in ["scripts/init.sh", "scripts/verify.sh"]:
        script_path = target / script_name
        checks.append(
            Check(
                id=f"script:executable:{script_name}",
                passed=script_path.is_file() and script_path.stat().st_mode & 0o111 != 0,
                message="Script is executable." if script_path.is_file() and script_path.stat().st_mode & 0o111 != 0 else "Script is missing or not executable.",
                path=str(script_path),
            )
        )

    if run_verify and (target / "scripts/verify.sh").is_file():
        completed = subprocess.run(
            ["bash", "scripts/verify.sh"],
            cwd=target,
            text=True,
            capture_output=True,
            check=False,
        )
        checks.append(
            Check(
                id="script:verify",
                passed=completed.returncode == 0,
                message=completed.stdout.strip() if completed.returncode == 0 else completed.stderr.strip(),
                path=str(target / "scripts/verify.sh"),
            )
        )

    return ValidationReport(target=target, checks=checks)
