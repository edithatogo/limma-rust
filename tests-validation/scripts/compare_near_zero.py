#!/usr/bin/env python3
"""Receive every invented named output row; report, never revise the v1 gate."""
import argparse
import csv
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

FIELDS = (
    "estimate", "stdev_unscaled", "s2_post", "ordinary_se", "moderated_se",
    "df_residual", "df_total", "t", "p_value", "adj_p_value", "ci_lower", "ci_upper",
)


def numeric(value):
    return math.nan if value == "NA" else float(value)


def v1_matches(field, actual, reference):
    if math.isnan(reference):
        return math.isnan(actual)
    if not math.isfinite(reference) or not math.isfinite(actual):
        return actual == reference
    if field in ("estimate", "ci_lower", "ci_upper"):
        bound = 1e-10
    elif field in ("p_value", "adj_p_value"):
        bound = max(1e-12, 1e-8 * abs(reference))
    else:
        bound = (1e-6 if field == "df_total" else 1e-8) * abs(reference)
    return abs(actual - reference) <= bound


def verify_reference_inputs(fixture, reference):
    for name in ("input_log2.csv", "design.csv", "contrasts.csv"):
        with (fixture / name).open(newline="") as source, (reference / name).open(newline="") as replay:
            expected, actual = csv.reader(source), csv.reader(replay)
            header = next(expected)
            if next(actual) != header:
                raise ValueError("independent R input columns differ")
            for a, b in zip(expected, actual, strict=True):
                if len(a) != len(header) or len(b) != len(header) or a[0] != b[0]:
                    raise ValueError("independent R input row identity differs")
                if any(numeric(x).hex() != numeric(y).hex() for x, y in zip(a[1:], b[1:], strict=True)):
                    raise ValueError("independent R input binary64 or missingness differs")


def receive_case(fixture, received, reference=None):
    truth = json.loads((fixture / "exact_ordinary_oracle.json").read_text())
    ids = [row["feature"] for row in truth]
    metadata = json.loads((received / "metadata.json").read_text())
    with (received / "estimates.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if (len(set(ids)) != len(ids) or metadata["contract_id"] != "limma-named-contrasts-v1"
            or metadata["input_scale"] != "log2_methylation_odds"
            or metadata["feature_ids"] != ids or metadata["contrast_ids"] != ["case_minus_control"]
            or [row["feature_id"] for row in rows] != ids
            or any(row["contrast_id"] != "case_minus_control"
                   or row["input_scale"] != "log2_methylation_odds" for row in rows)):
        raise ValueError("named family or scale differs")
    oracle = None
    if reference is not None:
        verify_reference_inputs(fixture, reference)
        with (reference / "oracle.csv").open(newline="") as stream:
            oracle = list(csv.DictReader(stream))
        if [row["row"] for row in oracle] != ids:
            raise ValueError("independent R family order differs")
        with (reference / "toptable.csv").open(newline="") as stream:
            table = list(csv.DictReader(stream))
        if [row["row"] for row in table] != ids:
            raise ValueError("independent R interval order differs")
        for row, interval in zip(oracle, table, strict=True):
            row.update(ci_lower=interval["CI.L"], ci_upper=interval["CI.R"])
    diagnostics = []
    for i, (expected, row) in enumerate(zip(truth, rows, strict=True)):
        values = {field: numeric(row[field]) for field in FIELDS}
        non_estimable = row["non_estimable"]
        if non_estimable not in ("true", "false"):
            raise ValueError("invalid non-estimable flag")
        held = expected["status"] == "rank_deficient"
        record = {"feature": expected["feature"], "exact_rank_deficient": held,
                  "native_non_estimable": non_estimable == "true",
                  "rank_agreement": held == (non_estimable == "true")}
        if not held:
            exact = Fraction(expected["coefficient_exact"])
            # Subtract the actual binary64 as a rational, not an already-rounded oracle.
            actual = values["estimate"]
            record.update(exact_coefficient=str(exact),
                          absolute_coefficient_error=(float(abs(Fraction.from_float(actual) - exact))
                                                      if math.isfinite(actual) else None),
                          coefficient_sign_agreement=math.isfinite(actual) and (
                              (actual > 0) - (actual < 0) == (exact > 0) - (exact < 0)),
                          ordinary_se_error=(abs(values["ordinary_se"] - math.sqrt(float(
                              Fraction(expected["residual_variance_exact"]) *
                              Fraction(expected["unscaled_variance_exact"]))))
                              if math.isfinite(values["ordinary_se"]) else None))
        if oracle is not None:
            record["v1_failed_fields"] = [field for field in FIELDS
                if not v1_matches(field, values[field], numeric(oracle[i][field]))]
        diagnostics.append(record)
    return {"features": len(rows), "rank_disagreements": sum(not r["rank_agreement"] for r in diagnostics),
            "v1_status": "not_run" if oracle is None else
                ("fail" if any(r["v1_failed_fields"] for r in diagnostics) else "pass"),
            "rows": diagnostics}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("received", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    result = {"schema_version": 1, "scope": "synthetic diagnostic only",
              "production_accepted": False, "tolerance_changed": False,
              "cases": {name: receive_case(args.fixtures / name, args.received / name,
                  args.reference / name if args.reference is not None else None)
                  for name in ("balanced", "near_collinear")}}
    # Keep complete bytes and exact hashes; the report is not an acceptance gate.
    result["files"] = [{"role": role, "path": p.relative_to(root).as_posix(),
                       "size_bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        for role, root in (("fixture", args.fixtures), ("native", args.received),
                           ("R_reference", args.reference)) if root is not None
        for p in sorted(root.rglob("*")) if p.is_file()]
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
