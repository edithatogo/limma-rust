"""Failure-oriented tests for the consumer boundary; central statistics remain inherited."""

from __future__ import annotations

import copy
import io
import os
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Generator
from contextlib import contextmanager, redirect_stderr
from datetime import UTC, datetime, timedelta
from email.message import Message
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest.mock import MagicMock, patch

import performance_canary as p

REVISION = "a" * 40
IDENTITY: dict[str, Any] = {
    "repository": "edithatogo/limma-rust",
    "run_id": "123",
    "run_attempt": "1",
    "source_revision": REVISION,
}
HOSTED = {
    "GITHUB_ACTIONS": "true",
    "RUNNER_ENVIRONMENT": "github-hosted",
    "GITHUB_REPOSITORY": "edithatogo/limma-rust",
    "GITHUB_RUN_ID": "123",
    "GITHUB_RUN_ATTEMPT": "1",
    "GITHUB_SHA": REVISION,
    "RUNNER_NAME": "runner-0",
    "ImageOS": "ubuntu24",
    "ImageVersion": "fixed-image",
}


def item(path: str, raw: bytes, central: bool = False) -> dict[str, Any]:
    result: dict[str, Any] = {
        "path": path,
        "size_bytes": len(raw),
        "git_blob": p.git_blob(raw),
    }
    if central:
        result["sha256"] = p.digest(raw)
    return result


def fixture(root: Path) -> dict[str, Any]:
    frozen: list[dict[str, Any]] = []
    for path in sorted(p.FROZEN_PATHS):
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = (path + "\n").encode("ascii")
        target.write_bytes(raw)
        frozen.append(item(path, raw))
    for name in (p.WORKFLOW, "src/lib.rs", "Cargo.toml"):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name + "\n", encoding="utf-8")
    return {
        "schema_version": 1,
        "repository": "edithatogo/repository-standards",
        "revision": "b" * 40,
        "admission": "received",
        "receiving_run_url": "https://github.com/edithatogo/repository-standards/actions/runs/42",
        "files": [item(path, b"# fixture\n", True) for path in sorted(p.REQUIRED_FILES)],
        "protocol": copy.deepcopy(p.PROTOCOL),
        "oracle_source_revision": "c" * 40,
        "frozen_oracle": frozen,
    }


class Engine(ModuleType):
    def __init__(self) -> None:
        super().__init__("measurement_fixture")
        self.mismatch = False

    def run_bounded(self, _argv: list[str], **_kwargs: Any) -> bytes:
        return b"qualified-fixture-output\n"

    def measure_block(self, plan: dict[str, Any]) -> dict[str, Any]:
        mode = plan["arms"]["candidate"]["argv"][-1]
        return {
            "plan": copy.deepcopy(plan),
            "collector_instrumentation_detected": False,
            "observations": [
                {
                    "arm": arm,
                    "status": "output_mismatch"
                    if (
                        arm == "candidate"
                        and mode in ("wrong-output", "skipped-work")
                        or self.mismatch
                    )
                    else "completed",
                }
                for _ in range(4)
                for arm in ("baseline", "candidate")
            ],
        }

    def summarize_block(self, plan: dict[str, Any], raw: dict[str, Any]) -> dict[str, Any]:
        if raw["plan"] != plan:
            raise ValueError("fixture_plan_binding")
        return {"pair": {"pair_id": plan["block_id"]}}

    def evaluate_blocks(
        self, pairs: list[tuple[dict[str, Any], dict[str, Any]]], **kwargs: Any
    ) -> dict[str, Any]:
        for plan, raw in pairs:
            self.summarize_block(plan, raw)
        if kwargs["expected_pairs"] != 6:
            raise ValueError("expected_cohort_changed")
        return {"classification": "inconclusive", "attempted_blocks": len(pairs)}


class Research(ModuleType):
    def __init__(self) -> None:
        super().__init__("research_fixture")

    def verify_artifacts(self, record: dict[str, Any], root: Path) -> dict[str, Any]:
        definition = record["definition"]
        if record["run_id"] != "sha256:" + p.digest(p.canonical(definition)):
            raise ValueError("fixture_definition_identity")
        references = [
            *(definition[key] for key in ("protocol", "pipeline", "environment", "parameters")),
            *definition["inputs"],
            *record["attempt"]["evidence"],
            *record["attempt"]["outputs"],
        ]
        for reference in references:
            if p.digest(p.read_bytes(root / reference["locator"])) != reference["sha256"]:
                raise ValueError("fixture_artifact_digest")
        return {"envelope_valid": True, "scientific_status_verified": False}


def provider_records() -> dict[int, dict[str, Any]]:
    return {
        block: {
            "id": 100 + block,
            "runner_id": 200 + block,
            "runner_name": f"runner-{block}",
            "name": f"Named workload block {block}",
            "run_id": 123,
            "run_attempt": 1,
            "head_sha": REVISION,
            "started_at": "2026-12-19T00:00:00Z",
            "completed_at": "2026-12-19T00:01:00Z",
            "html_url": "https://github.com/job",
        }
        for block in range(6)
    }


class BoundaryTests(unittest.TestCase):
    def test_pin_requires_exact_protocol_complete_inventory_and_receiving(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pin = fixture(Path(temporary))
            self.assertEqual(p.validate_pin(pin), pin)
            with self.assertRaises(ValueError):
                p.validate_pin([])
            mutations: list[tuple[str, Any]] = [
                ("schema_version", True),
                ("revision", "main"),
                ("revision", "0" * 40),
                ("admission", "pending_receiving"),
                ("receiving_run_url", ""),
                ("oracle_source_revision", "main"),
                ("repository", "other/repository"),
                ("protocol", {**p.PROTOCOL, "expected_pairs": 1}),
                ("files", []),
                ("frozen_oracle", {}),
            ]
            for name, value in mutations:
                changed = copy.deepcopy(pin)
                changed[name] = value
                with self.subTest(field=name, value=value), self.assertRaises(ValueError):
                    p.validate_pin(changed)
            for field, value in (
                ("path", "../other.py"),
                ("size_bytes", True),
                ("size_bytes", 0),
                ("git_blob", "0" * 40),
                ("sha256", "0" * 64),
            ):
                changed = copy.deepcopy(pin)
                changed["files"][0][field] = value
                with self.subTest(field=field), self.assertRaises(ValueError):
                    p.validate_pin(changed)
            changed = copy.deepcopy(pin)
            changed["files"][1] = changed["files"][0]
            with self.assertRaises(ValueError):
                p.validate_pin(changed)
            changed = copy.deepcopy(pin)
            changed["unexpected"] = True
            with self.assertRaises(ValueError):
                p.validate_pin(changed)

    def test_strict_json_bounded_files_and_frozen_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pin = fixture(root)
            self.assertEqual(len(p.frozen_oracle(root, pin)), 26)
            sample = root / "sample"
            p.write(sample, {"a": 1})
            self.assertEqual(p.load(sample), {"a": 1})
            with self.assertRaises(FileExistsError):
                p.write(sample, {})
            self.assertEqual(p.fingerprint(sample)["sha256"], p.digest(sample.read_bytes()))
            for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b""):
                sample.write_bytes(raw)
                with self.assertRaises(ValueError):
                    p.load(sample)
            with self.assertRaises(ValueError):
                p.fingerprint(sample)
            sample.write_bytes(b"a" * 65)
            with patch.object(p, "MAX_FILE", 1), self.assertRaises(ValueError):
                p.fingerprint(sample)
            with self.assertRaises(ValueError):
                p.read_bytes(sample, 1)
            alias = root / "alias"
            alias.symlink_to(sample)
            with self.assertRaises(ValueError):
                p.read_bytes(alias)
            with self.assertRaises(ValueError):
                p.read_bytes(root)
            with self.assertRaises(ValueError):
                p.verified(b"changed", pin["files"][0])
            (root / pin["frozen_oracle"][0]["path"]).write_bytes(b"altered oracle")
            with self.assertRaises(ValueError):
                p.frozen_oracle(root, pin)

    def test_downloader_verifies_before_any_import_and_loader_cleans_up(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pin = fixture(root)
            destination = root / "tools"

            def response(*_args: Any, **_kwargs: Any) -> io.BytesIO:
                return io.BytesIO(b"# fixture\n")

            with patch.object(p, "urlopen", side_effect=response):
                p.download(pin, destination)
            with p.inherited(destination, pin) as (engine, research):
                self.assertEqual(engine.__name__, "performance_measurement")
                self.assertEqual(research.__name__, "research_evidence")
                self.assertIn("bounded_process", sys.modules)
            self.assertFalse(any(name in sys.modules for name in p.MODULES))
            with patch.dict(sys.modules, {"bounded_process": ModuleType("collision")}):
                with self.assertRaises(ValueError), p.inherited(destination, pin):
                    pass
            with patch.object(p.importlib.util, "spec_from_file_location", return_value=None):
                with self.assertRaises(ValueError), p.inherited(destination, pin):
                    pass
            self.assertFalse(any(name in sys.modules for name in p.MODULES))
            (destination / pin["files"][0]["path"]).write_bytes(b"changed")
            with self.assertRaises(ValueError), p.inherited(destination, pin):
                pass
            with patch.object(p, "urlopen", return_value=io.BytesIO(b"wrong")):
                with self.assertRaises(ValueError):
                    p.download(pin, root / "bad-download")

    def test_command_source_and_runtime_observe_the_actual_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture(root)
            result = subprocess.CompletedProcess(["fixed"], 0, b"out", b"err")
            with patch.object(p.subprocess, "run", return_value=result) as run:
                with patch.dict(os.environ, {"LIMMA_FRESH_REFERENCE_DIR": "override"}):
                    self.assertEqual(p.command(["fixed"], root), b"outerr")
                self.assertNotIn("LIMMA_FRESH_REFERENCE_DIR", run.call_args.kwargs["env"])
                with patch.object(p, "MAX_FILE", 1), self.assertRaises(ValueError):
                    p.command(["fixed"], root)
            with patch.object(p, "command", return_value=b"src/lib.rs\0Cargo.toml\0"):
                self.assertEqual(set(p.source_snapshot(root)), {"src/lib.rs", "Cargo.toml"})
            library = root / "library.so"
            library.write_bytes(b"library")
            binary = root / "binary"
            binary.write_bytes(b"binary")

            def invoke(argv: list[str], _root: Path) -> bytes:
                return str(library).encode() if argv[0] == "ldd" else b"rustc fixture"

            with (
                patch.object(p, "command", side_effect=invoke),
                patch.object(Path, "read_text", return_value="model name : CPU\nflags : one"),
                patch.dict(os.environ, HOSTED),
            ):
                actual = p.runtime(root, binary)
                self.assertEqual(actual["binary"], p.fingerprint(binary))
                self.assertIn(str(library), actual["shared_libraries"])
                with patch.object(p, "command", return_value=b"static"):
                    with self.assertRaises(ValueError):
                        p.runtime(root, binary)
                with patch.object(Path, "read_text", return_value="unknown"):
                    with self.assertRaises(ValueError):
                        p.runtime(root, binary)

    def test_hosted_identity_and_control_failures_are_explicit(self) -> None:
        with patch.dict(os.environ, HOSTED, clear=True):
            self.assertEqual(p.hosted_identity(), IDENTITY)
            self.assertEqual(p.hosted_identity(5)["job_name"], "Named workload block 5")
            for field, value in (
                ("GITHUB_ACTIONS", "false"),
                ("RUNNER_ENVIRONMENT", "self-hosted"),
                ("GITHUB_RUN_ID", "0"),
                ("GITHUB_RUN_ATTEMPT", "bad"),
                ("GITHUB_SHA", "main"),
            ):
                with patch.dict(os.environ, {field: value}), self.assertRaises(ValueError):
                    p.hosted_identity(0)
            for invalid in (-1, 6, True):
                with self.assertRaises(ValueError):
                    p.hosted_identity(invalid)
        self.assertFalse(p.control_matches("normal", {"collector_instrumentation_detected": True}))
        self.assertFalse(
            p.control_matches(
                "normal",
                {
                    "collector_instrumentation_detected": False,
                    "observations": [{"arm": "baseline", "status": "timeout_unknown"}],
                },
            )
        )

    def test_provider_assignments_require_six_distinct_completed_runners(self) -> None:
        records = provider_records()
        jobs = [{**job, "status": "completed", "conclusion": "success"} for job in records.values()]
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)

            def observe(data: dict[str, Any]) -> dict[int, dict[str, Any]]:
                raw = p.canonical(data)
                with patch.object(p, "urlopen", return_value=io.BytesIO(raw)):
                    return p.provider_jobs(IDENTITY, output)

            self.assertEqual(observe({"total_count": 6, "jobs": jobs}), records)
            with self.assertRaises(ValueError):
                observe({"total_count": 7, "jobs": jobs})
            with self.assertRaises(ValueError):
                observe({"total_count": 5, "jobs": jobs[:-1]})
            for field, value in (
                ("runner_id", jobs[1]["runner_id"]),
                ("id", 0),
                ("run_id", 124),
                ("run_attempt", 2),
                ("status", "queued"),
                ("conclusion", "failure"),
                ("runner_name", ""),
            ):
                changed = copy.deepcopy(jobs)
                changed[0][field] = value
                with self.subTest(field=field), self.assertRaises(ValueError):
                    observe({"total_count": 6, "jobs": changed})
            with patch.object(p, "MAX_FILE", 1), self.assertRaises(ValueError):
                observe({"total_count": 6, "jobs": jobs})


class CohortTests(unittest.TestCase):
    @contextmanager
    def workspace(self) -> Generator[tuple[Path, dict[str, Any], Engine]]:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pin = fixture(root)
            engine = Engine()
            research = Research()

            @contextmanager
            def inherited(
                _directory: Path, _pin: dict[str, Any]
            ) -> Generator[tuple[ModuleType, ModuleType]]:
                yield engine, research

            def command(argv: list[str], _root: Path, timeout: int = 30) -> bytes:
                self.assertGreater(timeout, 0)
                return REVISION.encode() if argv[0] == "git" else b"1 passed; 0 failed;\n"

            with (
                patch.dict(os.environ, HOSTED, clear=True),
                patch.object(p, "inherited", side_effect=inherited),
                patch.object(p, "command", side_effect=command),
                patch.object(p, "source_snapshot", return_value={"source": "f" * 64}),
                patch.object(p, "runtime", return_value={"cpu": "fixture", "binary": "d" * 64}),
                patch.object(p, "provider_jobs", return_value=provider_records()),
            ):
                yield root, pin, engine

    def populate(self, root: Path, pin: dict[str, Any], count: int = 6) -> Path:
        inputs = root / "blocks"
        inputs.mkdir()
        for block in range(count):
            folder = inputs / f"block-{block}"
            folder.mkdir()
            with patch.dict(os.environ, {"RUNNER_NAME": f"runner-{block}"}):
                p.collect(root, folder, root / "unused-tools", pin, block)
        return inputs

    def test_six_jobs_reuse_one_pair_per_job_and_keep_all_controls(self) -> None:
        with self.workspace() as (root, pin, _engine):
            inputs = self.populate(root, pin)
            output = root / "aggregate"
            output.mkdir()
            result = p.aggregate(root, inputs, output, root / "unused-tools", pin)
            self.assertEqual(result["missing_blocks"], [])
            self.assertEqual(len(result["comparisons_by_runtime_stratum"]), 8)
            for comparison in result["comparisons_by_runtime_stratum"].values():
                self.assertEqual(comparison["attempted_blocks"], 6)
            self.assertFalse(result["speedup_claim"])
            self.assertFalse(result["scientific_admission"])
            self.assertFalse(result["statistical_independence_attested"])
            block = inputs / "block-0"
            self.assertEqual(len(list(block.glob("*/raw.json"))), 8)
            self.assertEqual(len(list(block.glob("*/verification.json"))), 8)
            first = p.load(block / "complete-normal/plan.json")
            second = p.load(inputs / "block-1/complete-normal/plan.json")
            self.assertEqual(first["run_id"], second["run_id"])
            self.assertNotEqual(first["block_id"], second["block_id"])
            self.assertNotEqual(first["first_arm"], second["first_arm"])

    def test_missing_jobs_keep_the_predeclared_six_and_changed_strata_do_not_pool(self) -> None:
        with self.workspace() as (root, pin, _engine):
            inputs = self.populate(root, pin, count=5)
            output = root / "aggregate"
            output.mkdir()
            result = p.aggregate(root, inputs, output, root / "unused-tools", pin)
            self.assertEqual(result["missing_blocks"], [5])
            self.assertEqual(result["status"], "incomplete")
            extra = inputs / "block-5"
            extra.mkdir()
            with (
                patch.dict(os.environ, {"RUNNER_NAME": "runner-5"}),
                patch.object(p, "runtime", return_value={"cpu": "different", "binary": "d" * 64}),
            ):
                p.collect(root, extra, root / "unused-tools", pin, 5)
            separate = root / "separate"
            separate.mkdir()
            result = p.aggregate(root, inputs, separate, root / "unused-tools", pin)
            self.assertEqual(len(result["comparisons_by_runtime_stratum"]), 16)
            self.assertEqual(
                {
                    value["attempted_blocks"]
                    for value in result["comparisons_by_runtime_stratum"].values()
                },
                {1, 5},
            )

    def test_wrong_stale_and_partial_records_fail_closed(self) -> None:
        mutations: list[tuple[str, Any]] = [
            ("block.json", {**IDENTITY, "block": 0, "runner_name": "old", "job_name": "stale"}),
            ("producer-pin.json", {}),
            ("protocol.json", {**p.PROTOCOL, "expected_pairs": 1}),
            ("source.json", {"source": "wrong"}),
            ("oracle.json", {}),
            ("controls.json", {}),
            ("complete-normal/parameters.json", {"case": "missing", "candidate_control": "normal"}),
            ("complete-normal/plan.json", {}),
        ]
        for name, changed in mutations:
            with self.subTest(path=name), self.workspace() as (root, pin, _engine):
                inputs = self.populate(root, pin, count=1)
                (inputs / "block-0" / name).write_bytes(p.canonical(changed))
                output = root / "aggregate"
                output.mkdir()
                with self.assertRaises((ValueError, KeyError)):
                    p.aggregate(root, inputs, output, root / "unused-tools", pin)
        for field in ("definition", "outputs", "raw", "workflow", "qualification", "extra"):
            with self.subTest(field=field), self.workspace() as (root, pin, _engine):
                inputs = self.populate(root, pin, count=1)
                folder = inputs / "block-0"
                record_path = folder / "complete-normal/research-run.json"
                record = p.load(record_path)
                if field == "definition":
                    record["definition"]["source_revision"] = "d" * 40
                elif field == "outputs":
                    record["attempt"]["outputs"] = record["attempt"]["outputs"][:1]
                elif field == "raw":
                    (folder / "complete-normal/raw.json").write_bytes(b"{}")
                elif field == "workflow":
                    (folder / "workflow.yml").write_bytes(b"wrong")
                elif field == "qualification":
                    (folder / "qualification.log").write_bytes(b"0 passed; 0 failed;")
                else:
                    (inputs / "unexpected").mkdir()
                record_path.write_bytes(p.canonical(record))
                output = root / "aggregate"
                output.mkdir()
                with self.assertRaises((ValueError, KeyError)):
                    p.aggregate(root, inputs, output, root / "unused-tools", pin)

    def test_collection_preserves_failed_controls_and_rejects_drift(self) -> None:
        for mode in ("checkout", "oracle-test", "empty-output", "control", "source", "runtime"):
            with self.subTest(mode=mode), self.workspace() as (root, pin, engine):
                output = root / "block"
                output.mkdir()
                if mode == "control":
                    engine.mismatch = True
                target: Any
                value: Any
                if mode == "checkout":
                    target, value = "command", b"wrong"
                elif mode == "oracle-test":
                    target, value = "command", REVISION.encode()
                elif mode == "empty-output":
                    target, value = "run_bounded", b""
                elif mode == "source":
                    target, value = "source_snapshot", [{"source": "first"}, {"source": "changed"}]
                elif mode == "runtime":
                    target, value = "runtime", [{"cpu": "first"}, {"cpu": "changed"}]
                else:
                    target, value = "source_snapshot", {"source": "f" * 64}
                owner: Any = engine if mode == "empty-output" else p
                options = (
                    {"side_effect": value}
                    if mode in ("source", "runtime")
                    else {"return_value": value}
                )
                with patch.object(owner, target, **options), self.assertRaises(ValueError):
                    p.collect(root, output, root / "unused-tools", pin, 0)
                if mode == "control":
                    self.assertTrue((output / "controls.json").exists())
                    self.assertEqual(len(list(output.glob("*/raw.json"))), 8)

    def test_cli_retains_failure_and_requires_operation_inputs(self) -> None:
        with self.workspace() as (root, pin, _engine):
            path = root / p.PIN_PATH
            path.parent.mkdir(parents=True, exist_ok=True)
            p.write(path, pin)
            with patch.object(p, "ROOT", root):
                with (
                    patch.object(
                        sys, "argv", ["performance", "download", "--tools", str(root / "tools")]
                    ),
                    patch.object(p, "download") as download,
                ):
                    self.assertEqual(p.main(), 0)
                    download.assert_called_once()
                cases = [
                    ["collect"],
                    ["collect", "--output", str(root / "no-block")],
                    ["aggregate", "--output", str(root / "no-input")],
                    ["collect", "--output", str(root / "failed"), "--block", "0"],
                ]
                for extra in cases:
                    with (
                        patch.object(
                            sys, "argv", ["performance", *extra, "--tools", str(root / "tools")]
                        ),
                        patch.object(p, "collect", side_effect=ValueError("fixture failure")),
                        redirect_stderr(io.StringIO()),
                    ):
                        self.assertEqual(p.main(), 1)
                self.assertEqual(p.load(root / "failed/failure.json")["status"], "failed")
                for index, missing in enumerate(([], [5])):
                    with (
                        patch.object(
                            sys,
                            "argv",
                            [
                                "performance",
                                "aggregate",
                                "--tools",
                                str(root / "tools"),
                                "--input",
                                str(root / "input"),
                                "--output",
                                str(root / f"result-{index}"),
                            ],
                        ),
                        patch.object(p, "aggregate", return_value={"missing_blocks": missing}),
                    ):
                        self.assertEqual(p.main(), 1 if missing else 0)
                with (
                    patch.object(
                        sys,
                        "argv",
                        [
                            "performance",
                            "collect",
                            "--tools",
                            str(root / "tools"),
                            "--output",
                            str(root / "success"),
                            "--block",
                            "0",
                        ],
                    ),
                    patch.object(p, "collect") as collect,
                ):
                    self.assertEqual(p.main(), 0)
                    collect.assert_called_once()


def window_fixture(days: int = 14) -> tuple[dict[str, Any], dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    cohorts: dict[str, Any] = {}
    for day in range(days):
        created = p.WINDOW_START + timedelta(days=day, hours=3, minutes=17)
        run = {
            "id": 1000 + day,
            "run_attempt": 1,
            "head_sha": REVISION,
            "event": "schedule",
            "head_branch": "main",
            "path": p.WORKFLOW,
            "status": "completed",
            "conclusion": "success",
            "created_at": created.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        runs.append(run)
        comparisons: dict[str, Any] = {}
        for case in p.CASES:
            for mode in p.MODES:
                wrong = mode in {"wrong-output", "skipped-work"}
                classification = (
                    "inconclusive"
                    if wrong
                    else "regression_signal"
                    if mode == "slowdown"
                    else "within_budget_signal"
                )
                comparisons[f"{case}/{mode}/{'e' * 64}"] = {
                    "schema_version": 1,
                    "classification": classification,
                    "expected_pairs": 6,
                    "attempted_blocks": 6,
                    "observed_pairs": 6,
                    "usable_pairs": 0 if wrong else 6,
                    "budget_basis_points": 500,
                    "block_summaries": [
                        {"rejection_reasons": ["stdout_oracle_mismatch"] if wrong else []}
                        for _ in range(6)
                    ],
                }
        cohorts[str(run["id"])] = {
            "schema_version": 1,
            "identity": {
                **IDENTITY,
                "run_id": str(run["id"]),
            },
            "expected_blocks": [0, 1, 2, 3, 4, 5],
            "missing_blocks": [],
            "status": "collected",
            "distinct_provider_runner_assignments_observed": True,
            "comparisons_by_runtime_stratum": comparisons,
            "maintenance": {
                "window": copy.deepcopy(p.WINDOW_POLICY),
                "event": "schedule",
                "observed_at": (created + timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "closure": {
                    "producer_pin": "b" * 64,
                    "protocol": p.digest(p.canonical(p.PROTOCOL)),
                    "oracle": "c" * 64,
                    "source": "d" * 64,
                },
            },
        }
    return {"total_count": len(runs), "workflow_runs": runs}, cohorts


class WindowTests(unittest.TestCase):
    def test_fourteen_day_receipt_keeps_all_days_and_separate_admission_holds(self) -> None:
        inventory, cohorts = window_fixture()
        result = p.assess_window(inventory, cohorts, p.WINDOW_END)
        self.assertEqual(result["status"], "observation_window_complete")
        self.assertEqual(result["distinct_observation_days"], 14)
        self.assertEqual(len(result["qualified_distinct_days"]), 14)
        self.assertEqual(result["missing_elapsed_dates"], [])
        self.assertEqual(result["pending_dates"], [])
        self.assertFalse(result["durable_retention_verified"])
        self.assertFalse(result["scientific_admission"])
        self.assertFalse(result["frontier_maturity_certified"])
        self.assertEqual(result["source_anchor_run_id"], "1000")
        self.assertTrue(
            all(row["expected_blocks"] == list(range(6)) for row in result["observations"])
        )
        self.assertIn("new prospective window", result["rollback"])

    def test_ten_days_do_not_manufacture_fourteen_elapsed_days(self) -> None:
        inventory, cohorts = window_fixture(10)
        result = p.assess_window(inventory, cohorts, p.WINDOW_START + timedelta(days=10, hours=1))
        self.assertEqual(len(result["qualified_distinct_days"]), 10)
        self.assertIn("fourteen_day_window_not_elapsed", result["holds"])
        self.assertEqual(result["status"], "held")
        self.assertEqual(len(result["pending_dates"]), 4)
        empty = p.assess_window(
            {"total_count": 0, "workflow_runs": []}, {}, p.WINDOW_START - timedelta(seconds=1)
        )
        self.assertIn("initial_scheduled_source_closure_unavailable", empty["holds"])
        self.assertEqual(empty["source_anchor_run_id"], None)

    def test_same_day_repetitions_missing_dates_and_budget_cannot_disappear(self) -> None:
        inventory, cohorts = window_fixture()
        for run in inventory["workflow_runs"]:
            run["created_at"] = "2026-12-20T03:17:00Z"
            cohorts[str(run["id"])]["maintenance"]["observed_at"] = "2026-12-20T04:00:00Z"
        result = p.assess_window(inventory, cohorts, p.WINDOW_END)
        self.assertEqual(result["distinct_observation_days"], 1)
        self.assertEqual(len(result["qualified_distinct_days"]), 1)
        self.assertEqual(len(result["missing_elapsed_dates"]), 13)
        self.assertIn("same_day_repeats_cannot_add_maturity", result["holds"])
        self.assertIn("fewer_than_ten_distinct_qualified_days", result["holds"])
        extra = copy.deepcopy(inventory["workflow_runs"][-1])
        extra["id"] = 9999
        inventory["workflow_runs"].append(extra)
        inventory["total_count"] += 1
        self.assertIn(
            "scheduled_cohort_budget_exceeded",
            p.assess_window(inventory, cohorts, p.WINDOW_END)["holds"],
        )

    def test_delayed_assessment_cannot_replace_expired_first_observation(self) -> None:
        inventory, cohorts = window_fixture()
        now = p.WINDOW_END + timedelta(hours=12)
        ready = p.assess_window(inventory, cohorts, now)
        self.assertEqual(ready["status"], "observation_window_complete")
        self.assertEqual(len(ready["qualified_distinct_days"]), 14)
        self.assertFalse(ready["durable_retention_verified"])
        cohorts.pop("1000")
        held = p.assess_window(inventory, cohorts, now)
        self.assertEqual(held["status"], "held")
        self.assertEqual(held["source_anchor_run_id"], "1000")
        self.assertEqual(held["source_anchor_revision"], REVISION)
        self.assertEqual(len(held["observations"]), 14)
        self.assertIn("missing_or_expired_cohort_artifact", held["observations"][0]["holds"])
        self.assertFalse(held["durable_retention_verified"])

    def test_failures_reruns_expiry_and_missing_blocks_are_retained(self) -> None:
        inventory, cohorts = window_fixture()
        inventory["workflow_runs"][1]["conclusion"] = "failure"
        inventory["workflow_runs"][2]["run_attempt"] = 2
        cohorts.pop("1003")
        cohorts["1004"]["missing_blocks"] = [5]
        cohorts["1004"]["status"] = "incomplete"
        cohorts["1005"]["distinct_provider_runner_assignments_observed"] = False
        inventory["workflow_runs"].pop()
        inventory["total_count"] -= 1
        result = p.assess_window(inventory, cohorts, p.WINDOW_END)
        self.assertEqual(len(result["observations"]), 13)
        self.assertEqual(result["missing_elapsed_dates"], ["2027-01-02"])
        reasons = {reason for row in result["observations"] for reason in row["holds"]}
        self.assertIn("provider_run_failed_missing_or_incomplete", reasons)
        self.assertIn("scheduled_rerun_not_an_original_observation", reasons)
        self.assertIn("missing_or_expired_cohort_artifact", reasons)
        self.assertIn("missing_or_changed_six_block_family", reasons)
        self.assertEqual(result["status"], "held")

    def test_source_runtime_producer_and_oracle_drift_do_not_reset_the_window(self) -> None:
        for field in ("producer_pin", "protocol", "oracle", "source", "runtime", "revision"):
            with self.subTest(field=field):
                inventory, cohorts = window_fixture()
                changed = cohorts["1001"]
                if field == "runtime":
                    key, value = changed["comparisons_by_runtime_stratum"].popitem()
                    changed["comparisons_by_runtime_stratum"][key[:-64] + "f" * 64] = value
                elif field == "revision":
                    inventory["workflow_runs"][1]["head_sha"] = "f" * 40
                    changed["identity"]["source_revision"] = "f" * 40
                else:
                    changed["maintenance"]["closure"][field] = "f" * 64
                result = p.assess_window(inventory, cohorts, p.WINDOW_END)
                self.assertTrue(result["observations"][1]["holds"])
                self.assertEqual(result["source_anchor_run_id"], "1000")
                self.assertEqual(result["status"], "held")
        inventory, cohorts = window_fixture()
        cohorts.pop("1000")
        result = p.assess_window(inventory, cohorts, p.WINDOW_END)
        self.assertEqual(result["source_anchor_run_id"], "1000")
        self.assertIn("initial_scheduled_source_closure_unavailable", result["holds"])

    def test_noisy_split_and_wrong_control_receipts_remain_inconclusive(self) -> None:
        changes: list[tuple[str, Any]] = [
            ("classification", "inconclusive"),
            ("expected_pairs", 5),
            ("attempted_blocks", 5),
            ("observed_pairs", 5),
            ("usable_pairs", 5),
            ("block_summaries", [{"rejection_reasons": ["within_block_spread"]}] * 6),
        ]
        for field, value in changes:
            with self.subTest(field=field):
                _, cohorts = window_fixture(1)
                cohort = cohorts["1000"]
                cohort["comparisons_by_runtime_stratum"][f"complete/normal/{'e' * 64}"][field] = (
                    value
                )
                self.assertTrue(p.cohort_holds(cohort))
        _, cohorts = window_fixture(1)
        original = cohorts["1000"]
        for change in ("none", "unknown", "split", "invalid", "rejection", "missing"):
            cohort = copy.deepcopy(original)
            comparisons = cohort["comparisons_by_runtime_stratum"]
            if change == "none":
                cohort["comparisons_by_runtime_stratum"] = None
            elif change == "unknown":
                comparisons["unexpected"] = {}
            elif change == "split":
                comparisons[f"complete/normal/{'f' * 64}"] = comparisons[
                    f"complete/normal/{'e' * 64}"
                ]
            elif change == "invalid":
                comparisons[f"complete/normal/{'e' * 64}"] = []
            elif change == "rejection":
                comparisons[f"complete/wrong-output/{'e' * 64}"]["usable_pairs"] = 6
            else:
                comparisons.pop(f"complete/normal/{'e' * 64}")
            with self.subTest(change=change):
                self.assertTrue(p.cohort_holds(cohort))

    def test_wrong_window_identity_closure_and_timestamps_are_held(self) -> None:
        for change in ("identity", "binding", "window", "event", "time", "closure", "digest"):
            with self.subTest(change=change):
                inventory, cohorts = window_fixture(1)
                cohort = cohorts["1000"]
                if change == "identity":
                    cohort["identity"]["run_id"] = "old"
                elif change == "binding":
                    cohort.pop("maintenance")
                elif change == "window":
                    cohort["maintenance"]["window"] = {}
                elif change == "event":
                    cohort["maintenance"]["event"] = "workflow_dispatch"
                elif change == "time":
                    cohort["maintenance"]["observed_at"] = "bad"
                elif change == "closure":
                    cohort["maintenance"]["closure"] = None
                else:
                    cohort["maintenance"]["closure"]["oracle"] = "bad"
                result = p.assess_window(inventory, cohorts, p.WINDOW_END)
                self.assertTrue(result["observations"][0]["holds"])
        inventory, cohorts = window_fixture(1)
        with self.assertRaisesRegex(ValueError, "future"):
            p.assess_window(inventory, cohorts, p.WINDOW_START)
        with self.assertRaisesRegex(ValueError, "utc"):
            p.assess_window(inventory, cohorts, datetime(2027, 1, 3))

    def test_provider_inventory_is_complete_bounded_and_owned(self) -> None:
        inventory, _ = window_fixture(1)
        self.assertEqual(len(p.window_runs(inventory)), 1)
        invalid_inventories: tuple[Any, ...] = (
            [],
            {},
            {"total_count": True, "workflow_runs": []},
            {"total_count": 2, "workflow_runs": inventory["workflow_runs"]},
        )
        for invalid in invalid_inventories:
            with self.assertRaises(ValueError):
                p.window_runs(invalid)
        for key, value in (
            ("id", True),
            ("id", 0),
            ("run_attempt", 0),
            ("event", "push"),
            ("head_branch", "other"),
            ("path", "other.yml"),
            ("head_sha", "0" * 40),
            ("created_at", "2027-01-03T03:17:00Z"),
        ):
            changed = copy.deepcopy(inventory)
            changed["workflow_runs"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                p.window_runs(changed)
        duplicate = copy.deepcopy(inventory)
        duplicate["workflow_runs"] *= 2
        duplicate["total_count"] = 2
        with self.assertRaises(ValueError):
            p.window_runs(duplicate)
        with patch.object(p, "MAX_WINDOW_RUNS", 0), self.assertRaises(ValueError):
            p.window_runs(inventory)
        for value in ("bad", None, "2026-99-99T00:00:00Z"):
            with self.assertRaises(ValueError):
                p.utc_timestamp(value)

    def test_schedule_is_finite_and_same_day_reruns_do_not_add_cohorts(self) -> None:
        inventory, _ = window_fixture(1)
        identity = {**IDENTITY, "run_id": "1000"}
        now = p.WINDOW_START + timedelta(hours=4)
        self.assertTrue(p.schedule_decision("schedule", identity, inventory, now)["collect"])
        for event in ("pull_request", "push", "workflow_dispatch"):
            self.assertTrue(p.schedule_decision(event, identity, {}, p.WINDOW_END)["collect"])
        self.assertFalse(
            p.schedule_decision("schedule", identity, {}, p.WINDOW_START - timedelta(seconds=1))[
                "collect"
            ]
        )
        expired = p.schedule_decision("schedule", identity, {}, p.WINDOW_END)
        self.assertFalse(expired["collect"])
        self.assertTrue(expired["assess"])
        for later in (p.WINDOW_END + timedelta(days=1), datetime(2028, 1, 3, tzinfo=UTC)):
            later_decision = p.schedule_decision("schedule", identity, {}, later)
            self.assertFalse(later_decision["collect"])
            self.assertFalse(later_decision["assess"])
            for event in ("pull_request", "push", "workflow_dispatch"):
                ordinary = p.schedule_decision(event, identity, {}, later)
                self.assertTrue(ordinary["collect"])
                self.assertFalse(ordinary["assess"])
        self.assertFalse(
            p.schedule_decision("schedule", identity, inventory, now + timedelta(days=1))["collect"]
        )
        duplicate = copy.deepcopy(inventory["workflow_runs"][0])
        duplicate["id"] = 1001
        inventory["workflow_runs"].append(duplicate)
        inventory["total_count"] = 2
        self.assertFalse(
            p.schedule_decision("schedule", {**identity, "run_id": "1001"}, inventory, now)[
                "collect"
            ]
        )
        inventory["workflow_runs"][0]["run_attempt"] = 2
        self.assertFalse(
            p.schedule_decision("schedule", {**identity, "run_attempt": "2"}, inventory, now)[
                "collect"
            ]
        )
        invalid_calls: list[tuple[str, dict[str, Any], dict[str, Any], datetime]] = [
            ("unknown", identity, {}, now),
            ("schedule", identity, inventory, datetime(2026, 12, 20)),
            ("schedule", {**identity, "run_id": "999"}, inventory, now),
            ("schedule", identity, inventory, now),
        ]
        for args in invalid_calls:
            with self.assertRaises(ValueError):
                p.schedule_decision(*args)

    def test_inventory_observation_and_window_cli_use_bounded_native_outputs(self) -> None:
        inventory, cohorts = window_fixture()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.dict(os.environ, {**HOSTED, "GITHUB_TOKEN": "fixture-token"}, clear=True):
                observed = root / "observed"
                observed.mkdir()
                with patch.object(
                    p, "urlopen", return_value=io.BytesIO(p.canonical(inventory))
                ) as request:
                    self.assertEqual(p.window_inventory(observed), inventory)
                    self.assertIn(
                        "created=2026-12-20..2027-01-02", request.call_args.args[0].full_url
                    )
                    self.assertEqual(
                        len((observed / "artifact-requests.tsv").read_text().splitlines()), 14
                    )
                with patch.dict(os.environ, {"GITHUB_TOKEN": ""}), self.assertRaises(ValueError):
                    p.window_inventory(observed)
                with (
                    patch.object(p, "MAX_FILE", 1),
                    patch.object(p, "urlopen", return_value=io.BytesIO(b"oversized")),
                    self.assertRaises(ValueError),
                ):
                    p.window_inventory(observed)
            for key, cohort in cohorts.items():
                folder = observed / f"run-{key}"
                folder.mkdir()
                p.write(folder / "cohort.json", cohort)
                p.write(folder / "provider-jobs.json", {})
                p.write(folder / "provider-jobs.raw.json", {"total_count": 0, "jobs": []})
                (folder / "download-exit.txt").write_bytes(b"0\n")
            output = root / "assessment"
            output.mkdir()
            with (
                patch.dict(os.environ, {**HOSTED, "GITHUB_EVENT_NAME": "schedule"}, clear=True),
                patch.object(p, "datetime") as clock,
            ):
                clock.now.return_value = p.WINDOW_END
                clock.strptime.side_effect = datetime.strptime
                self.assertEqual(p.window_operation("assess-window", output, observed), 0)
            assessed = p.load(output / "window-assessment.json")
            self.assertEqual(assessed["identity"], IDENTITY)
            self.assertEqual(assessed["event"], "schedule")
            (observed / "run-1001/cohort.json").write_bytes(b"bad")
            held = root / "held"
            held.mkdir()
            with (
                patch.dict(os.environ, {**HOSTED, "GITHUB_EVENT_NAME": "schedule"}, clear=True),
                patch.object(p, "datetime") as clock,
            ):
                clock.now.return_value = p.WINDOW_END
                clock.strptime.side_effect = datetime.strptime
                self.assertEqual(p.window_operation("assess-window", held, observed), 1)
            with self.assertRaises(ValueError):
                p.window_operation("assess-window", root, None)
            with patch.object(p, "window_inventory") as fetch:
                self.assertEqual(p.window_operation("window-inventory", root, None), 0)
                fetch.assert_called_once_with(root)

    def test_failed_or_incomplete_download_cannot_count_a_parseable_cohort(self) -> None:
        cases: tuple[tuple[str, bytes | None], ...] = (
            ("download-exit.txt", None),
            ("download-exit.txt", b"1\n"),
            ("download-exit.txt", b"0\n1\n"),
            ("download-exit.txt", b""),
            ("provider-jobs.json", None),
            ("provider-jobs.json", b"invalid"),
            ("provider-jobs.raw.json", None),
            ("provider-jobs.raw.json", b"[]"),
        )
        for member, replacement in cases:
            with self.subTest(member=member, replacement=replacement):
                inventory, cohorts = window_fixture()
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    observed = root / "history"
                    observed.mkdir()
                    p.write(observed / "provider-runs.json", inventory)
                    for key, cohort in cohorts.items():
                        folder = observed / f"run-{key}"
                        folder.mkdir()
                        p.write(folder / "cohort.json", cohort)
                        p.write(folder / "provider-jobs.json", {})
                        p.write(folder / "provider-jobs.raw.json", {"total_count": 0, "jobs": []})
                        (folder / "download-exit.txt").write_bytes(b"0\n")
                    target = observed / "run-1000" / member
                    if replacement is None:
                        target.unlink()
                    else:
                        target.write_bytes(replacement)
                    cohort_path = observed / "run-1000/cohort.json"
                    original = cohort_path.read_bytes()
                    output = root / "assessment"
                    output.mkdir()
                    with (
                        patch.dict(
                            os.environ, {**HOSTED, "GITHUB_EVENT_NAME": "schedule"}, clear=True
                        ),
                        patch.object(p, "datetime") as clock,
                    ):
                        clock.now.return_value = p.WINDOW_END
                        clock.strptime.side_effect = datetime.strptime
                        self.assertEqual(p.window_operation("assess-window", output, observed), 1)
                    result = p.load(output / "window-assessment.json")
                    self.assertEqual(result["status"], "held")
                    self.assertEqual(len(result["observations"]), 14)
                    self.assertEqual(len(result["qualified_distinct_days"]), 13)
                    self.assertNotIn("2026-12-20", result["qualified_distinct_days"])
                    self.assertEqual(result["source_anchor_run_id"], "1000")
                    reason = (
                        "cohort_download_failed_or_unrecorded"
                        if member == "download-exit.txt"
                        else "incomplete_or_invalid_cohort_artifact"
                    )
                    self.assertIn(reason, result["observations"][0]["holds"])
                    self.assertNotIn(
                        "initial_scheduled_source_closure_unavailable", result["holds"]
                    )
                    self.assertEqual(cohort_path.read_bytes(), original)
                    self.assertEqual(result["identity"], IDENTITY)
                    self.assertEqual(result["event"], "schedule")
                    self.assertFalse(result["durable_retention_verified"])

    def test_admission_outputs_assessment_even_without_a_received_producer_pin(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            github_output = root / "github-output"
            env = {**HOSTED, "GITHUB_EVENT_NAME": "schedule", "GITHUB_OUTPUT": str(github_output)}
            with patch.dict(os.environ, env, clear=True), patch.object(p, "datetime") as clock:
                clock.now.return_value = p.WINDOW_END
                target = root / "admission"
                target.mkdir()
                self.assertEqual(p.window_operation("admit", target, None), 0)
            self.assertEqual(github_output.read_text(), "collect=false\nassess=true\n")
            with (
                patch.object(sys, "argv", ["performance", "admit", "--output", str(root / "cli")]),
                patch.object(p, "window_operation", return_value=0) as operation,
            ):
                self.assertEqual(p.main(), 0)
                operation.assert_called_once()
            with (
                patch.object(sys, "argv", ["performance", "admit"]),
                redirect_stderr(io.StringIO()),
            ):
                self.assertEqual(p.main(), 1)
            with (
                patch.object(sys, "argv", ["performance", "download"]),
                redirect_stderr(io.StringIO()),
            ):
                self.assertEqual(p.main(), 1)


class UrlopenRetryTests(unittest.TestCase):
    def test_retries_transient_failures(self) -> None:
        request = p.Request("https://example.invalid/file")
        response = MagicMock()
        failures = [
            p.HTTPError(request.full_url, 503, "unavailable", Message(), None),
            p.URLError("connection reset"),
        ]
        with (
            patch.object(p, "stdlib_urlopen", side_effect=[*failures, response]) as opener,
            patch.object(p.time, "sleep") as sleep,
        ):
            self.assertIs(p.urlopen(request, timeout=30), response)
        self.assertEqual(opener.call_count, 3)
        sleep.assert_any_call(5.0)
        sleep.assert_any_call(10.0)
        self.assertEqual(sleep.call_count, 2)

    def test_does_not_retry_other_http_errors(self) -> None:
        request = p.Request("https://example.invalid/file")
        failure = p.HTTPError(request.full_url, 404, "missing", Message(), None)
        with (
            patch.object(p, "stdlib_urlopen", side_effect=failure) as opener,
            patch.object(p.time, "sleep") as sleep,
            self.assertRaises(p.HTTPError),
        ):
            p.urlopen(request, timeout=30)
        self.assertEqual(opener.call_count, 1)
        sleep.assert_not_called()

    def test_gives_up_after_five_http_failures(self) -> None:
        request = p.Request("https://example.invalid/file")
        failure = p.HTTPError(request.full_url, 503, "unavailable", Message(), None)
        with (
            patch.object(p, "stdlib_urlopen", side_effect=failure) as opener,
            patch.object(p.time, "sleep"),
            self.assertRaises(p.HTTPError),
        ):
            p.urlopen(request, timeout=30)
        self.assertEqual(opener.call_count, 5)

    def test_gives_up_after_five_url_failures(self) -> None:
        request = p.Request("https://example.invalid/file")
        with (
            patch.object(p, "stdlib_urlopen", side_effect=p.URLError("down")) as opener,
            patch.object(p.time, "sleep"),
            self.assertRaises(p.URLError),
        ):
            p.urlopen(request, timeout=30)
        self.assertEqual(opener.call_count, 5)


if __name__ == "__main__":
    unittest.main()
