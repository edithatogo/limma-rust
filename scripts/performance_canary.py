#!/usr/bin/env python3
"""Qualify limma's synthetic named workload with the inherited central harness."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import re
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from typing import Any, cast
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
PIN_PATH = "conductor/performance-harness.json"
WORKFLOW = ".github/workflows/performance-qualification.yml"
CASES = ("complete", "missing")
MODES = ("normal", "slowdown", "wrong-output", "skipped-work")
MODULES = ("bounded_process", "paired_performance_budget", "performance_measurement", "research_evidence")
REQUIRED_FILES = {f"scripts/{name}.py" for name in MODULES} | {
    "schemas/research-evidence-run.schema.json",
    "tooling/estate-evidence-requirements.txt",
}
MAX_FILE = 2 * 1024 * 1024
PROTOCOL: dict[str, Any] = {
    "kind": "limma_named_synthetic_runner_cohort_v1",
    "expected_pairs": 6,
    "blocks": [0, 1, 2, 3, 4, 5],
    "cases": list(CASES),
    "controls": list(MODES),
    "fit_repeats_per_command": 64,
    "slowdown_milliseconds": 100,
    "repetitions": 3,
    "warmups": 1,
    "timeout_seconds": 2,
    "command_deadline_budget_seconds_per_block": 128,
    "output_limit_bytes": 65536,
    "max_spread_basis_points": 2000,
    "budget_basis_points": 500,
    "env": {"LANG": "C", "LC_ALL": "C", "RUST_BACKTRACE": "0"},
}
ORACLE_TEST = "named_results_preserve_full_reference_universe_and_scaled_uncertainty"
RECIPE_PATHS = (
    "tests/named_consumer.rs",
    "tests/common/mod.rs",
    "tests/common/matrix.rs",
    "docs/named-consumer-v1.md",
    "tests-validation/scripts/fresh_reference.R",
    "tests-validation/scripts/reference-environment.json",
    "tests-validation/scripts/reference-packages.sha256.tsv",
    "tests-validation/scripts/install_reference_debian.sh",
)
FIXTURE_NAMES = (
    "input_log2.csv",
    "design.csv",
    "contrasts.csv",
    "contrasts_stdev_unscaled.csv",
    "ebayes_robFALSE_trendFALSE_moderated_se.csv",
    "ebayes_robFALSE_trendFALSE_scalars.csv",
    "lmfit_scalars.csv",
    "ebayes_robFALSE_trendFALSE_toptable_1.csv",
    "ebayes_robFALSE_trendFALSE_toptable_2.csv",
)
FROZEN_PATHS = set(RECIPE_PATHS) | {
    f"tests-validation/fresh-reference/{case}/{name}"
    for case in CASES
    for name in FIXTURE_NAMES
}


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def git_blob(raw: bytes) -> str:
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw, usedforsecurity=False).hexdigest()


def read_bytes(path: Path, limit: int = MAX_FILE) -> bytes:
    if path.resolve(strict=True) != path.absolute() or not path.is_file():
        raise ValueError("linked_or_nonregular_input")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if not raw or len(raw) > limit:
        raise ValueError("empty_or_oversized_input")
    return raw


def fingerprint(path: Path) -> dict[str, Any]:
    size = 0
    value = hashlib.sha256()
    with path.open("rb") as stream:
        while raw := stream.read(65536):
            size += len(raw)
            if size > 64 * MAX_FILE:
                raise ValueError("oversized_runtime_file")
            value.update(raw)
    if not size:
        raise ValueError("empty_runtime_file")
    return {"size_bytes": size, "sha256": value.hexdigest()}


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def reject_constant(_value: str) -> Any:
    raise ValueError("nonfinite_json")


def load(path: Path) -> Any:
    return json.loads(read_bytes(path), object_pairs_hook=unique_object, parse_constant=reject_constant)


def write(path: Path, value: Any) -> None:
    with path.open("xb") as stream:
        stream.write(canonical(value) + b"\n")


def validate_pin(value: Any) -> dict[str, Any]:
    fields = {
        "schema_version", "repository", "revision", "admission",
        "receiving_run_url", "files", "protocol", "oracle_source_revision", "frozen_oracle",
    }
    if type(value) is not dict:
        raise ValueError("invalid_pin")
    pin = cast(dict[str, Any], value)
    if (
        set(pin) != fields
        or type(pin["schema_version"]) is not int
        or pin["schema_version"] != 1
        or pin["repository"] != "edithatogo/repository-standards"
        or not re.fullmatch(r"[0-9a-f]{40}", str(pin["revision"]))
        or not str(pin["revision"]).strip("0")
        or pin["admission"] != "received"
        or not re.fullmatch(
            r"https://github\.com/edithatogo/repository-standards/actions/runs/[1-9][0-9]*",
            str(pin["receiving_run_url"]),
        )
        or canonical(pin["protocol"]) != canonical(PROTOCOL)
        or not re.fullmatch(r"[0-9a-f]{40}", str(pin["oracle_source_revision"]))
        or not str(pin["oracle_source_revision"]).strip("0")
    ):
        raise ValueError("unreceived_or_incompatible_pin")
    for key, paths in (("files", REQUIRED_FILES), ("frozen_oracle", FROZEN_PATHS)):
        items = cast(list[dict[str, Any]], pin[key])
        if type(items) is not list or len(items) != len(paths):
            raise ValueError("incomplete_pin")
        seen: set[str] = set()
        for item in items:
            expected = {"path", "size_bytes", "git_blob"} | ({"sha256"} if key == "files" else set())
            if (
                type(item) is not dict
                or set(item) != expected
                or type(item["path"]) is not str
                or item["path"] not in paths
                or item["path"] in seen
                or type(item["size_bytes"]) is not int
                or not 0 < item["size_bytes"] <= MAX_FILE
                or not re.fullmatch(r"[0-9a-f]{40}", str(item["git_blob"]))
                or not str(item["git_blob"]).strip("0")
                or key == "files"
                and (
                    not re.fullmatch(r"[0-9a-f]{64}", str(item["sha256"]))
                    or not str(item["sha256"]).strip("0")
                )
            ):
                raise ValueError("invalid_pin_member")
            seen.add(item["path"])
    return pin


def verified(raw: bytes, item: dict[str, Any]) -> bytes:
    if (
        len(raw) != item["size_bytes"]
        or git_blob(raw) != item["git_blob"]
        or "sha256" in item and digest(raw) != item["sha256"]
    ):
        raise ValueError("pinned_bytes_changed")
    return raw


def download(pin: dict[str, Any], destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=False)
    for item in pin["files"]:
        url = f"https://raw.githubusercontent.com/{pin['repository']}/{pin['revision']}/{item['path']}"
        with urlopen(url, timeout=20) as response:
            raw = verified(response.read(item["size_bytes"] + 1), item)
        path = destination / item["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)


@contextmanager
def inherited(directory: Path, pin: dict[str, Any]) -> Iterator[tuple[ModuleType, ModuleType]]:
    if any(name in sys.modules for name in MODULES):
        raise ValueError("ambient_module_collision")
    for item in pin["files"]:
        verified(read_bytes(directory / item["path"]), item)
    try:
        for name in MODULES:
            spec = importlib.util.spec_from_file_location(name, directory / "scripts" / f"{name}.py")
            if spec is None or spec.loader is None:
                raise ValueError("unloadable_inherited_module")
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
        yield sys.modules["performance_measurement"], sys.modules["research_evidence"]
    finally:
        for name in MODULES:
            sys.modules.pop(name, None)


def frozen_oracle(root: Path, pin: dict[str, Any]) -> dict[str, str]:
    return {
        item["path"]: digest(verified(read_bytes(root / item["path"]), item))
        for item in pin["frozen_oracle"]
    }


def command(argv: list[str], root: Path, timeout: int = 30) -> bytes:
    env = os.environ.copy()
    for key in ("MD_GOLDEN_CORPUS_DIR", "LIMMA_FRESH_REFERENCE_DIR"):
        env.pop(key, None)
    result = subprocess.run(
        argv, cwd=root, env=env, capture_output=True, check=True, timeout=timeout
    )
    if len(result.stdout) + len(result.stderr) > MAX_FILE:
        raise ValueError("command_output_limit")
    return result.stdout + result.stderr


def source_snapshot(root: Path) -> dict[str, str]:
    paths = command(["git", "ls-files", "-z", "src", "Cargo.toml", "Cargo.lock",
                     "rust-toolchain.toml", "examples/benchmark_named.rs",
                     "scripts/performance_canary.py", PIN_PATH, WORKFLOW], root).split(b"\0")
    return {
        os.fsdecode(path): digest(read_bytes(root / os.fsdecode(path)))
        for path in paths if path
    }


def runtime(root: Path, binary: Path) -> dict[str, Any]:
    linkage = command(["ldd", str(binary)], root).decode("utf-8")
    libraries = sorted({part for line in linkage.splitlines() for part in line.split()
                        if part.startswith("/")})
    if not libraries:
        raise ValueError("missing_runtime_linkage")
    cpu = Path("/proc/cpuinfo").read_text(encoding="utf-8")
    labels = {"model name", "flags", "microcode", "cpu family", "model", "stepping"}
    observed = sorted({line.strip() for line in cpu.splitlines()
                       if line.split(":", 1)[0].strip() in labels})
    if not observed:
        raise ValueError("missing_cpu_context")
    return {
        "binary": fingerprint(binary),
        "shared_libraries": {path: fingerprint(Path(path)) for path in libraries},
        "rustc": command(["rustc", "+1.95.0", "-Vv"], root).decode("utf-8"),
        "python": platform.python_version(),
        "system": platform.system(),
        "machine": platform.machine(),
        "kernel": platform.release(),
        "cpu": observed,
        "logical_cpus": os.cpu_count(),
        "image_os": os.environ["ImageOS"],
        "image_version": os.environ["ImageVersion"],
        "working_directory": str(root),
    }


def hosted_identity(block: int | None = None) -> dict[str, Any]:
    if (
        os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
        or os.name != "posix"
        or os.environ.get("GITHUB_REPOSITORY") != "edithatogo/limma-rust"
    ):
        raise ValueError("requires_public_standard_hosted_workflow")
    value: dict[str, Any] = {
        "repository": os.environ["GITHUB_REPOSITORY"],
        "run_id": os.environ["GITHUB_RUN_ID"],
        "run_attempt": os.environ["GITHUB_RUN_ATTEMPT"],
        "source_revision": os.environ["GITHUB_SHA"],
    }
    if (
        any(not re.fullmatch(r"[1-9][0-9]*", value[key]) for key in ("run_id", "run_attempt"))
        or not re.fullmatch(r"[0-9a-f]{40}", value["source_revision"])
        or not value["source_revision"].strip("0")
        or block is not None and (type(block) is not int or block not in PROTOCOL["blocks"])
    ):
        raise ValueError("invalid_hosted_identity")
    if block is not None:
        value["block"] = block
        value["runner_name"] = os.environ["RUNNER_NAME"]
        value["job_name"] = f"Named workload block {block}"
    return value


def provider_jobs(identity: dict[str, Any], output: Path) -> dict[int, dict[str, Any]]:
    url = (
        "https://api.github.com/repos/edithatogo/limma-rust/actions/runs/"
        f"{identity['run_id']}/attempts/{identity['run_attempt']}/jobs?per_page=100"
    )
    with urlopen(url, timeout=20) as response:
        raw = response.read(MAX_FILE + 1)
    if len(raw) > MAX_FILE:
        raise ValueError("provider_response_limit")
    (output / "provider-jobs.raw.json").write_bytes(raw)
    data: dict[str, Any] = json.loads(
        raw, object_pairs_hook=unique_object, parse_constant=reject_constant
    )
    jobs = cast(list[dict[str, Any]], data["jobs"])
    if data["total_count"] != len(jobs):
        raise ValueError("partial_provider_jobs")
    result: dict[int, dict[str, Any]] = {}
    identifiers: set[int] = set()
    runners: set[int] = set()
    for block in PROTOCOL["blocks"]:
        matching = [job for job in jobs if job["name"] == f"Named workload block {block}"]
        if len(matching) != 1:
            raise ValueError("missing_or_duplicate_provider_job")
        job = matching[0]
        if (
            job["run_id"] != int(identity["run_id"])
            or job["run_attempt"] != int(identity["run_attempt"])
            or job["status"] != "completed"
            or job["conclusion"] != "success"
            or type(job["id"]) is not int
            or job["id"] <= 0
            or job["id"] in identifiers
            or type(job["runner_id"]) is not int
            or job["runner_id"] <= 0
            or job["runner_id"] in runners
            or not isinstance(job["runner_name"], str)
            or not job["runner_name"]
        ):
            raise ValueError("unqualified_provider_assignment")
        identifiers.add(job["id"])
        runners.add(job["runner_id"])
        result[block] = {key: job[key] for key in (
            "id", "runner_id", "runner_name", "name", "run_id", "run_attempt",
            "head_sha", "started_at", "completed_at", "html_url",
        )}
    return result


def control_matches(mode: str, raw: dict[str, Any]) -> bool:
    if raw["collector_instrumentation_detected"]:
        return False
    return len(raw["observations"]) == 8 and all(
        row["status"] == (
            "output_mismatch" if row["arm"] == "candidate"
            and mode in ("wrong-output", "skipped-work") else "completed"
        )
        for row in raw["observations"]
    )


def reference(directory: Path, filename: str, role: str) -> dict[str, Any]:
    raw = read_bytes(directory / filename)
    return {
        "role": role, "locator": filename, "revision": "sha256:" + digest(raw),
        "sha256": digest(raw), "retention": "ephemeral",
    }


def definition(directory: Path, identity: dict[str, Any], case: str, mode: str) -> dict[str, Any]:
    return {
        "repository": identity["repository"],
        "source_revision": identity["source_revision"],
        "protocol": reference(directory, "protocol.json", "measurement-protocol"),
        "inputs": [
            reference(directory, "source.json", "source-closure"),
            reference(directory, "oracle.json", "frozen-independent-reference"),
            reference(directory, f"oracle-{case}.csv", "qualified-rust-byte-oracle"),
        ],
        "pipeline": reference(directory, "workflow.yml", "workflow-pipeline"),
        "environment": reference(directory, "environment.json", "runtime-environment"),
        "parameters": reference(directory, f"{case}-{mode}/parameters.json", "comparison-parameters"),
    }


def specification(
    root: Path, directory: Path, identity: dict[str, Any], case: str, mode: str
) -> dict[str, Any]:
    run_id = "sha256:" + digest(canonical(definition(directory, identity, case, mode)))
    context = digest(read_bytes(directory / "environment.json"))
    arm = {
        "source_revision": identity["source_revision"],
        "runtime_closure_sha256": context,
        "env": PROTOCOL["env"],
        "cwd": str(root),
    }
    binary = root / "target/release/examples/benchmark_named"
    workload = root / "tests-validation/fresh-reference" / case
    return {
        "schema_version": 1, "run_id": run_id,
        "attempt_id": f"gha-{identity['run_id']}-{identity['run_attempt']}-block-{identity['block']}",
        "block_id": digest(canonical(identity)),
        "context_sha256": context,
        "workload_sha256": digest(read_bytes(directory / "oracle.json")),
        "protocol_sha256": digest(read_bytes(directory / "protocol.json")),
        "expected_stdout_sha256": digest(read_bytes(directory / f"oracle-{case}.csv")),
        **{key: PROTOCOL[key] for key in (
            "repetitions", "warmups", "timeout_seconds", "output_limit_bytes",
            "max_spread_basis_points",
        )},
        "first_arm": "baseline" if identity["block"] % 2 == 0 else "candidate",
        "arms": {
            "baseline": {**arm, "argv": [str(binary), str(workload), "normal"]},
            "candidate": {**arm, "argv": [str(binary), str(workload), mode]},
        },
    }


def retain_envelope(
    directory: Path, identity: dict[str, Any], case: str, mode: str, research: ModuleType
) -> None:
    prefix = f"{case}-{mode}"
    spec = load(directory / prefix / "plan.json")
    record = {
        "schema_version": 1, "experiment_id": f"limma-named-{case}-{mode}-v1",
        "record_mode": "prospective", "definition": definition(directory, identity, case, mode),
        "run_id": spec["run_id"],
        "attempt": {
            "id": spec["attempt_id"], "observed_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "execution_status": "passed" if control_matches(
                mode, load(directory / prefix / "raw.json")) else "failed",
            "scientific_status": "not_assessed",
            "publication_status": "not_published",
            "evidence": [
                reference(directory, "block.json", "hosted-assignment"),
                reference(directory, "qualification.log", "independent-reference-replay"),
                reference(directory, "producer-pin.json", "received-producer-pin"),
                reference(directory, f"{prefix}/plan.json", "frozen-plan"),
            ],
            "outputs": [
                reference(directory, f"{prefix}/raw.json", "raw-observations"),
                reference(directory, f"{prefix}/evaluation.json", "advisory-evaluation"),
            ],
            "limitations": [
                "Historical independent R fixtures replayed; no fresh R process.",
                "A/A and declared controls do not establish optimization or scientific acceptance.",
                "One hosted matrix job contributes one block, regardless of repeated fits.",
                "Hardware/runtime strata remain separate; missing or noisy cohorts are inconclusive.",
                "Hosted assignment is declared; this tool does not authenticate provider provenance.",
                "CPU/RSS and process-tree memory are not measured by this short-CLI collector.",
                "Actions retention is temporary; durable publication uses the existing trusted publisher.",
                "Full-width numerical, production, canonical-runtime and owner-device holds remain open.",
            ],
        },
        "diagrams": {
            name: {"role": name, "retention": "held", "reason": "No diagram rendered by this workload."}
            for name in ("bpmn", "mermaid", "erd")
        },
    }
    write(directory / prefix / "research-run.json", record)
    write(directory / prefix / "verification.json", research.verify_artifacts(record, directory))


def collect(
    root: Path, directory: Path, tools: Path, pin: dict[str, Any], block: int
) -> None:
    identity = hosted_identity(block)
    actual = command(["git", "rev-parse", "HEAD"], root).decode("ascii").strip()
    if actual != identity["source_revision"]:
        raise ValueError("checkout_revision_mismatch")
    frozen = frozen_oracle(root, pin)
    source = source_snapshot(root)
    binary = root / "target/release/examples/benchmark_named"
    environment = runtime(root, binary)
    write(directory / "block.json", identity)
    write(directory / "producer-pin.json", pin)
    write(directory / "protocol.json", PROTOCOL)
    write(directory / "source.json", source)
    write(directory / "oracle.json", {
        "reference_source_revision": pin["oracle_source_revision"],
        "files": frozen, "test": ORACLE_TEST, "fresh_R_execution": False,
    })
    write(directory / "environment.json", environment)
    (directory / "workflow.yml").write_bytes(read_bytes(root / WORKFLOW))
    qualified = command([
        "cargo", "+1.95.0", "test", "--locked", "--release", "--test", "named_consumer",
        ORACLE_TEST, "--", "--exact", "--nocapture",
    ], root, timeout=300)
    (directory / "qualification.log").write_bytes(qualified)
    if b"1 passed; 0 failed;" not in qualified:
        raise ValueError("independent_reference_test_not_executed")
    controls: dict[str, bool] = {}
    with inherited(tools, pin) as (engine, research):
        for case in CASES:
            oracle = engine.run_bounded(
                [str(binary), str(root / "tests-validation/fresh-reference" / case), "normal"],
                env=PROTOCOL["env"], cwd=str(root), timeout=2, limit=65536,
            )
            if not oracle:
                raise ValueError("empty_oracle")
            (directory / f"oracle-{case}.csv").write_bytes(oracle)
            for mode in MODES:
                destination = directory / f"{case}-{mode}"
                destination.mkdir()
                write(destination / "parameters.json", {"case": case, "candidate_control": mode})
                plan = specification(root, directory, identity, case, mode)
                write(destination / "plan.json", plan)
                raw = engine.measure_block(plan)
                write(destination / "raw.json", raw)
                controls[f"{case}/{mode}"] = control_matches(mode, raw)
                evaluation = engine.evaluate_blocks(
                    [(plan, raw)], context_sha256=plan["context_sha256"],
                    budget_basis_points=PROTOCOL["budget_basis_points"], expected_pairs=6,
                )
                write(destination / "evaluation.json", evaluation)
                retain_envelope(directory, identity, case, mode, research)
    write(directory / "controls.json", controls)
    if not all(controls.values()):
        raise ValueError("measurement_control_failed")
    if source != source_snapshot(root) or frozen != frozen_oracle(root, pin):
        raise ValueError("source_or_reference_changed_during_measurement")
    if environment != runtime(root, binary):
        raise ValueError("runtime_changed_during_measurement")


def aggregate(
    root: Path, directory: Path, output: Path, tools: Path, pin: dict[str, Any]
) -> dict[str, Any]:
    identity = hosted_identity()
    groups: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {}
    missing: list[int] = []
    if command(["git", "rev-parse", "HEAD"], root).decode("ascii").strip() != identity["source_revision"]:
        raise ValueError("aggregation_checkout_mismatch")
    jobs = provider_jobs(identity, output)
    write(output / "provider-jobs.json", jobs)
    if any(path.name not in {f"block-{block}" for block in PROTOCOL["blocks"]}
           or path.is_symlink() or not path.is_dir() for path in directory.iterdir()):
        raise ValueError("unexpected_block_artifact")
    with inherited(tools, pin) as (engine, research):
        for block in PROTOCOL["blocks"]:
            folder = directory / f"block-{block}"
            if not (folder / "block.json").is_file():
                missing.append(block)
                continue
            assignment = {**identity, "block": block, "runner_name": jobs[block]["runner_name"],
                          "job_name": jobs[block]["name"]}
            if load(folder / "block.json") != assignment:
                raise ValueError("stale_or_wrong_block")
            if load(folder / "producer-pin.json") != pin or load(folder / "protocol.json") != PROTOCOL:
                raise ValueError("wrong_inherited_protocol")
            if load(folder / "source.json") != source_snapshot(root):
                raise ValueError("wrong_source_snapshot")
            oracle = load(folder / "oracle.json")
            if oracle != {
                "reference_source_revision": pin["oracle_source_revision"],
                "files": frozen_oracle(root, pin), "test": ORACLE_TEST, "fresh_R_execution": False,
            }:
                raise ValueError("wrong_oracle_recipe")
            if read_bytes(folder / "workflow.yml") != read_bytes(root / WORKFLOW):
                raise ValueError("wrong_workflow")
            if load(folder / "controls.json") != {
                f"{case}/{mode}": True for case in CASES for mode in MODES
            }:
                raise ValueError("failed_control_receipt")
            if b"1 passed; 0 failed;" not in read_bytes(folder / "qualification.log"):
                raise ValueError("missing_reference_qualification")
            for case in CASES:
                for mode in MODES:
                    child = folder / f"{case}-{mode}"
                    if load(child / "parameters.json") != {"case": case, "candidate_control": mode}:
                        raise ValueError("wrong_comparison_parameters")
                    plan = load(child / "plan.json")
                    if plan != specification(root, folder, assignment, case, mode):
                        raise ValueError("wrong_or_stale_plan")
                    record = load(child / "research-run.json")
                    if (
                        record["record_mode"] != "prospective"
                        or record["experiment_id"] != f"limma-named-{case}-{mode}-v1"
                        or record["definition"] != definition(folder, assignment, case, mode)
                        or record["run_id"] != plan["run_id"]
                        or record["attempt"]["id"] != plan["attempt_id"]
                        or record["attempt"]["execution_status"] != "passed"
                        or record["attempt"]["scientific_status"] != "not_assessed"
                        or record["attempt"]["publication_status"] != "not_published"
                    ):
                        raise ValueError("wrong_research_identity")
                    expected_evidence = [
                        reference(folder, name, role) for name, role in (
                            ("block.json", "hosted-assignment"),
                            ("qualification.log", "independent-reference-replay"),
                            ("producer-pin.json", "received-producer-pin"),
                            (f"{case}-{mode}/plan.json", "frozen-plan"),
                        )
                    ]
                    expected_outputs = [
                        reference(folder, f"{case}-{mode}/{name}", role) for name, role in (
                            ("raw.json", "raw-observations"),
                            ("evaluation.json", "advisory-evaluation"),
                        )
                    ]
                    if (record["attempt"]["evidence"] != expected_evidence
                            or record["attempt"]["outputs"] != expected_outputs):
                        raise ValueError("partial_or_wrong_artifact_inventory")
                    research.verify_artifacts(record, folder)
                    raw = load(child / "raw.json")
                    if not control_matches(mode, raw):
                        raise ValueError("wrong_control_output")
                    engine.summarize_block(plan, raw)
                    key = f"{case}/{mode}/{plan['context_sha256']}"
                    groups.setdefault(key, []).append((plan, raw))
        results: dict[str, Any] = {}
        for key, pairs in groups.items():
            results[key] = engine.evaluate_blocks(
                pairs, context_sha256=pairs[0][0]["context_sha256"],
                budget_basis_points=PROTOCOL["budget_basis_points"], expected_pairs=6,
            )
        summary: dict[str, Any] = {
            "schema_version": 1, "identity": identity, "expected_blocks": PROTOCOL["blocks"],
            "missing_blocks": missing, "comparisons_by_runtime_stratum": results,
            "status": "incomplete" if missing else "collected",
            "speedup_claim": False, "scientific_admission": False,
            "acceptance_authorized": False, "producer_authentication_verified": False,
            "durable_retention_verified": False,
            "distinct_provider_runner_assignments_observed": True,
            "statistical_independence_attested": False,
        }
        write(output / "cohort.json", summary)
        return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("download", "collect", "aggregate"))
    parser.add_argument("--tools", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--block", type=int)
    args = parser.parse_args()
    try:
        pin = validate_pin(load(ROOT / PIN_PATH))
        if args.operation == "download":
            download(pin, args.tools)
        else:
            if args.output is None:
                raise ValueError("output_required")
            args.output.mkdir(parents=True, exist_ok=False)
            if args.operation == "collect":
                if args.block is None:
                    raise ValueError("block_required")
                collect(ROOT, args.output, args.tools, pin, args.block)
            else:
                if args.input is None:
                    raise ValueError("input_required")
                result = aggregate(ROOT, args.input, args.output, args.tools, pin)
                if result["missing_blocks"]:
                    return 1
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        if args.output is not None and args.output.is_dir():
            failure = {"status": "failed", "reason": type(error).__name__, "acceptance_authorized": False}
            target = args.output / "failure.json"
            if not target.exists():
                write(target, failure)
        print(f"Performance qualification failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
