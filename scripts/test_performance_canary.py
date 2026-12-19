"""Failure-oriented tests for the consumer boundary; central statistics remain inherited."""

from __future__ import annotations

import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Iterator
from contextlib import contextmanager, redirect_stderr
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest.mock import patch

import performance_canary as p

REVISION = "a" * 40
IDENTITY: dict[str, Any] = {
    "repository": "edithatogo/limma-rust", "run_id": "123", "run_attempt": "1",
    "source_revision": REVISION,
}
HOSTED = {
    "GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "github-hosted",
    "GITHUB_REPOSITORY": "edithatogo/limma-rust", "GITHUB_RUN_ID": "123",
    "GITHUB_RUN_ATTEMPT": "1", "GITHUB_SHA": REVISION, "RUNNER_NAME": "runner-0",
    "ImageOS": "ubuntu24", "ImageVersion": "fixed-image",
}


def item(path: str, raw: bytes, central: bool = False) -> dict[str, Any]:
    result: dict[str, Any] = {
        "path": path, "size_bytes": len(raw), "git_blob": p.git_blob(raw),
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
        "schema_version": 1, "repository": "edithatogo/repository-standards",
        "revision": "b" * 40, "admission": "received",
        "receiving_run_url": "https://github.com/edithatogo/repository-standards/actions/runs/42",
        "files": [item(path, b"# fixture\n", True) for path in sorted(p.REQUIRED_FILES)],
        "protocol": copy.deepcopy(p.PROTOCOL), "oracle_source_revision": "c" * 40,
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
            "plan": copy.deepcopy(plan), "collector_instrumentation_detected": False,
            "observations": [
                {
                    "arm": arm,
                    "status": "output_mismatch" if (
                        arm == "candidate" and mode in ("wrong-output", "skipped-work")
                        or self.mismatch
                    ) else "completed",
                }
                for _ in range(4) for arm in ("baseline", "candidate")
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
            *definition["inputs"], *record["attempt"]["evidence"], *record["attempt"]["outputs"],
        ]
        for reference in references:
            if p.digest(p.read_bytes(root / reference["locator"])) != reference["sha256"]:
                raise ValueError("fixture_artifact_digest")
        return {"envelope_valid": True, "scientific_status_verified": False}


def provider_records() -> dict[int, dict[str, Any]]:
    return {
        block: {
            "id": 100 + block, "runner_id": 200 + block, "runner_name": f"runner-{block}",
            "name": f"Named workload block {block}", "run_id": 123, "run_attempt": 1,
            "head_sha": REVISION, "started_at": "2026-12-19T00:00:00Z",
            "completed_at": "2026-12-19T00:01:00Z", "html_url": "https://github.com/job",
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
                ("schema_version", True), ("revision", "main"), ("revision", "0" * 40),
                ("admission", "pending_receiving"), ("receiving_run_url", ""),
                ("oracle_source_revision", "main"), ("repository", "other/repository"),
                ("protocol", {**p.PROTOCOL, "expected_pairs": 1}),
                ("files", []), ("frozen_oracle", {}),
            ]
            for name, value in mutations:
                changed = copy.deepcopy(pin)
                changed[name] = value
                with self.subTest(field=name, value=value), self.assertRaises(ValueError):
                    p.validate_pin(changed)
            for field, value in (
                ("path", "../other.py"), ("size_bytes", True), ("size_bytes", 0),
                ("git_blob", "0" * 40), ("sha256", "0" * 64),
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
                ("GITHUB_ACTIONS", "false"), ("RUNNER_ENVIRONMENT", "self-hosted"),
                ("GITHUB_RUN_ID", "0"), ("GITHUB_RUN_ATTEMPT", "bad"), ("GITHUB_SHA", "main"),
            ):
                with patch.dict(os.environ, {field: value}), self.assertRaises(ValueError):
                    p.hosted_identity(0)
            for invalid in (-1, 6, True):
                with self.assertRaises(ValueError):
                    p.hosted_identity(invalid)
        self.assertFalse(p.control_matches("normal", {"collector_instrumentation_detected": True}))
        self.assertFalse(p.control_matches("normal", {
            "collector_instrumentation_detected": False,
            "observations": [{"arm": "baseline", "status": "timeout_unknown"}],
        }))

    def test_provider_assignments_require_six_distinct_completed_runners(self) -> None:
        records = provider_records()
        jobs = [
            {**job, "status": "completed", "conclusion": "success"}
            for job in records.values()
        ]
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
                ("runner_id", jobs[1]["runner_id"]), ("id", 0), ("run_id", 124),
                ("run_attempt", 2), ("status", "queued"), ("conclusion", "failure"),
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
    def workspace(self) -> Iterator[tuple[Path, dict[str, Any], Engine]]:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pin = fixture(root)
            engine = Engine()
            research = Research()

            @contextmanager
            def inherited(_directory: Path, _pin: dict[str, Any]) -> Iterator[tuple[ModuleType, ModuleType]]:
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
                {value["attempted_blocks"] for value in result["comparisons_by_runtime_stratum"].values()},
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
                options = {"side_effect": value} if mode in ("source", "runtime") else {"return_value": value}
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
                    patch.object(sys, "argv", ["performance", "download", "--tools", str(root / "tools")]),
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
                        patch.object(sys, "argv", ["performance", *extra, "--tools", str(root / "tools")]),
                        patch.object(p, "collect", side_effect=ValueError("fixture failure")),
                        redirect_stderr(io.StringIO()),
                    ):
                        self.assertEqual(p.main(), 1)
                self.assertEqual(p.load(root / "failed/failure.json")["status"], "failed")
                for index, missing in enumerate(([], [5])):
                    with (
                        patch.object(sys, "argv", [
                            "performance", "aggregate", "--tools", str(root / "tools"),
                            "--input", str(root / "input"), "--output", str(root / f"result-{index}"),
                        ]),
                        patch.object(p, "aggregate", return_value={"missing_blocks": missing}),
                    ):
                        self.assertEqual(p.main(), 1 if missing else 0)
                with (
                    patch.object(sys, "argv", [
                        "performance", "collect", "--tools", str(root / "tools"),
                        "--output", str(root / "success"), "--block", "0",
                    ]),
                    patch.object(p, "collect") as collect,
                ):
                    self.assertEqual(p.main(), 0)
                    collect.assert_called_once()


if __name__ == "__main__":
    unittest.main()
