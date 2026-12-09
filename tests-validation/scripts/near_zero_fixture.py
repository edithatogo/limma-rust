#!/usr/bin/env python3
"""Deterministic synthetic OLS contrast diagnostic. No R/Rust or moderation claim.
Generate new files into a new directory, never overwrite a reference.
The exact oracle uses the binary64 values actually written to the fixture.
"""
import argparse
import csv
import hashlib
import json
import math
from fractions import Fraction as F
from pathlib import Path


def solve(a, b):
    """Exact Gauss-Jordan solution; return None for a singular system."""
    n = len(b)
    aug = [list(row) + [v] for row, v in zip(a, b, strict=True)]
    for c in range(n):
        pivot = next((j for j in range(c, n) if aug[j][c]), None)
        if pivot is None:
            return None
        aug[c], aug[pivot] = aug[pivot], aug[c]
        d = aug[c][c]
        aug[c] = [v / d for v in aug[c]]
        for j in range(n):
            if j != c:
                d = aug[j][c]
                aug[j] = [v - d * w for v, w in zip(aug[j], aug[c], strict=True)]
    return [row[-1] for row in aug]


def dot(a, b):
    return sum((x * y for x, y in zip(a, b, strict=True)), F(0))


def p2(k):
    return F(2) ** k


def exact_fit(x, y):
    rows = [(list(map(F, r)), F.from_float(v)) for r, v in zip(x, y, strict=True) if not math.isnan(v)]
    xx, yy = zip(*rows, strict=True)
    cols = list(zip(*xx, strict=True))
    gram = [[dot(a, b) for b in cols] for a in cols]
    beta = solve(gram, [dot(a, yy) for a in cols])
    if beta is None:
        return {"status": "rank_deficient", "observed": len(rows)}
    c = [F(0), F(1), F(0)]
    weight = solve(gram, c)
    assert weight is not None
    df = len(rows) - len(c)
    rss = sum((v - dot(r, beta)) ** 2 for r, v in rows)
    assert df > 0 and rss > 0
    variance = rss / df
    unscaled_var = dot(c, weight)
    assert unscaled_var > 0
    effect = dot(c, beta)
    return {"status": "estimable", "observed": len(rows), "df": df,
            "coefficient_exact": str(effect), "residual_variance_exact": str(variance),
            "unscaled_variance_exact": str(unscaled_var),
            "ordinary_t": float(effect) / math.sqrt(float(variance * unscaled_var))}


def write_csv(path, header, rows):
    with path.open("x", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def fmt(x):
    return "NA" if math.isnan(x) else format(x, ".17g")


def build(out):
    out.mkdir(exist_ok=False, parents=True)
    result = {"schema_version": 1, "scope": "invented binary64 OLS contrast fixtures only", "scientific_admission": False, "production_accepted": False, "tolerance_changed": False, "cases": []}
    sample_ids = [f"synthetic_{i+1:02d}" for i in range(16)]
    rows = [(g, z, j) for g in (0, 1) for z in (-1, 1) for j in range(4)]
    for name, coupling in (("balanced", None), ("near_collinear", -12)):
        d = out / name
        d.mkdir()
        x = [[1.0, float(g), float(z if coupling is None else F(g) + p2(coupling) * z)] for g, z, _ in rows]
        design = ["intercept", "case", "nuisance"]
        write_csv(d / "design.csv", ["row", *design], [[s, *map(fmt, r)] for s,r in zip(sample_ids, x, strict=True)])
        write_csv(d / "contrasts.csv", ["row", "case_minus_control"], [[k, str(int(k == "case"))] for k in design])
        fixture_rows = []
        truth = []
        for missing in ("none", "one", "no_cases"):
            for scale in (-8, 0, 8):
                for baseline in (0, 20):
                    for exponent, sign in [(0,0)] + [(e,s) for e in (-8,-20,-32,-44,-52) for s in (-1,1)]:
                        effect = F(sign) * p2(exponent)
                        # Paired residuals give positive residual df/variance even at zero effect.
                        y = []
                        for g,z,j in rows:
                            value = p2(baseline) + p2(scale) * F((1,-1,2,-2)[j]) + (F(z) if coupling is None else F(g) + p2(coupling) * z) / 4 + effect*g
                            y.append(float(value))
                        if missing == "one":
                            y[0] = math.nan
                        elif missing == "no_cases":
                            y = [v if g == 0 else math.nan for v,(g,z,j) in zip(y,rows,strict=True)]
                        feature = f"f_{len(truth)+1:04d}"
                        exact = exact_fit(x,y)
                        fixture_rows.append([feature,*map(fmt,y)])
                        truth.append({"feature": feature, "missing": missing, "noise_scale_exponent": scale,
                                      "offset_exponent": baseline, "intended_signal": str(effect), **exact})
        write_csv(d / "input_log2.csv", ["row",*sample_ids], fixture_rows)
        (d / "exact_ordinary_oracle.json").write_text(json.dumps(truth,indent=2)+"\n", encoding="utf-8")
        result["cases"].append({"case": name, "features": len(truth), "estimable": sum(t["status"]=="estimable" for t in truth), "rank_deficient": sum(t["status"]=="rank_deficient" for t in truth), "exact_zero_estimable": sum(t.get("coefficient_exact")=="0" for t in truth), "min_nonzero_abs_coefficient": str(min(abs(F(t["coefficient_exact"])) for t in truth if t.get("coefficient_exact") not in (None,"0")))})
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    result=build(args.output)
    result["files"]=[{"path":p.relative_to(args.output).as_posix(),"size_bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(args.output.rglob("*")) if p.is_file()]
    (args.output/"generation_receipt.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result["cases"],indent=2))


if __name__=="__main__":
    main()
