from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from agent_harness.benchmarking import BenchmarkConfig, run_benchmark
from agent_harness.bootstrap import REQUIRED_FILES, bootstrap_project
from agent_harness.evals import run_eval
from agent_harness.runner import create_worker_packet, mark_feature
from agent_harness.validation import validate_project


class HarnessFlowTests(unittest.TestCase):
    def test_bootstrap_creates_valid_harness(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "project"
            bootstrap_project(target, "Build a small CRM")

            for required in REQUIRED_FILES:
                self.assertTrue((target / required).is_file(), required)

            report = validate_project(target, run_verify=True)
            self.assertTrue(report.passed, [check.to_json() for check in report.checks if not check.passed])

    def test_worker_packet_targets_next_failing_feature(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "project"
            bootstrap_project(target, "Build a todo app")

            packet = create_worker_packet(target)

            self.assertTrue(packet.is_file())
            self.assertIn("F-001", packet.read_text(encoding="utf-8"))

    def test_passing_feature_requires_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "project"
            bootstrap_project(target, "Build a todo app")

            with self.assertRaises(ValueError):
                mark_feature(target, "F-001", "passing", [])

            mark_feature(target, "F-001", "passing", ["scripts/verify.sh passed"])
            payload = json.loads((target / "features.json").read_text(encoding="utf-8"))
            self.assertEqual(payload["features"][0]["status"], "passing")
            self.assertEqual(payload["features"][0]["evidence"], ["scripts/verify.sh passed"])

    def test_eval_writes_scorecard_and_results(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            task = root / "task.json"
            task.write_text(
                json.dumps(
                    {
                        "id": "example",
                        "goal": "Build a tiny note app",
                        "features": [
                            {
                                "id": "NOTE-001",
                                "description": "Users can create notes.",
                                "acceptance_criteria": ["A note has text."],
                                "verification": ["Create a note and confirm it appears."],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            result = run_eval(task, root / "results")

            self.assertTrue((root / "results" / "results.json").is_file())
            self.assertTrue((root / "results" / "scorecard.md").is_file())
            self.assertGreater(result["metrics"]["harness_score"], result["metrics"]["baseline_score"])

    def test_benchmark_writes_leaderboard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            task = root / "task.json"
            task.write_text(
                json.dumps(
                    {
                        "id": "example",
                        "goal": "Build a tiny note app",
                        "features": [
                            {
                                "id": "NOTE-001",
                                "description": "Users can create notes.",
                                "acceptance_criteria": ["A note has text."],
                                "verification": ["Create a note and confirm it appears."],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            suite = root / "suite.json"
            suite.write_text(
                json.dumps(
                    {
                        "id": "suite",
                        "tasks": [str(task)],
                        "variants": [
                            {"id": "baseline", "mode": "baseline"},
                            {"id": "harness", "mode": "harness"},
                        ],
                    }
                ),
                encoding="utf-8",
            )

            result = run_benchmark(BenchmarkConfig(suite_path=suite, out_dir=root / "results"))

            self.assertTrue((root / "results" / "results.json").is_file())
            self.assertTrue((root / "results" / "scorecard.md").is_file())
            self.assertTrue((root / "results" / "leaderboard.csv").is_file())
            self.assertEqual(result["leaderboard"][0]["variant"], "harness")

    def test_benchmark_can_run_external_agent_command(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            task = root / "task.json"
            task.write_text(
                json.dumps(
                    {
                        "id": "example",
                        "goal": "Build a tiny note app",
                        "features": [
                            {
                                "id": "NOTE-001",
                                "description": "Users can create notes.",
                                "acceptance_criteria": ["A note has text."],
                                "verification": ["Create a note and confirm it appears."],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            suite = root / "suite.json"
            suite.write_text(
                json.dumps(
                    {
                        "id": "suite",
                        "tasks": [str(task)],
                        "variants": [{"id": "harness", "mode": "harness"}],
                    }
                ),
                encoding="utf-8",
            )
            fake_agent = root / "fake_agent.py"
            fake_agent.write_text(
                "from pathlib import Path\n"
                "Path('agent-marker.txt').write_text('agent ran', encoding='utf-8')\n",
                encoding="utf-8",
            )

            result = run_benchmark(
                BenchmarkConfig(
                    suite_path=suite,
                    out_dir=root / "results",
                    agent_command=f"python3 {fake_agent}",
                )
            )

            trial = result["trials"][0]
            workspace = root / "results" / trial["workspace"]
            self.assertTrue((workspace / "agent-marker.txt").is_file())
            self.assertTrue(trial["agent"]["success"])


if __name__ == "__main__":
    unittest.main()
