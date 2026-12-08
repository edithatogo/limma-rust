"""Diagnostic receiver boundary regressions, not producer numerical acceptance."""
import csv
import json
import math
import tempfile
import unittest
from pathlib import Path

from compare_near_zero import FIELDS, receive_case, v1_matches, verify_reference_inputs


class DiagnosticTests(unittest.TestCase):
    def test_v1_unchanged(self):
        self.assertTrue(v1_matches("t", 0.0, 0.0))
        self.assertFalse(v1_matches("t", 1e-16, 0.0))
        self.assertTrue(v1_matches("estimate", 1e-11, 0.0))
        self.assertFalse(v1_matches("estimate", 2e-10, 0.0))
        self.assertTrue(v1_matches("p_value", 1e-13, 0.0))
        self.assertFalse(v1_matches("p_value", 2e-12, 0.0))
        self.assertTrue(v1_matches("t", math.nan, math.nan))
        self.assertFalse(v1_matches("t", 0.0, math.nan))
        self.assertTrue(v1_matches("t", math.inf, math.inf))
        self.assertFalse(v1_matches("t", -math.inf, math.inf))

    def test_family_order_and_missing_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture, received = root / "fixture", root / "received"
            fixture.mkdir()
            received.mkdir()
            truth = [
                dict(feature="f_0001", status="estimable", coefficient_exact="0",
                     residual_variance_exact="1", unscaled_variance_exact="1"),
                dict(feature="f_0002", status="rank_deficient"),
            ]
            (fixture / "exact_ordinary_oracle.json").write_text(json.dumps(truth))
            (received / "metadata.json").write_text(json.dumps(dict(
                contract_id="limma-named-contrasts-v1", input_scale="log2_methylation_odds",
                feature_ids=["f_0001", "f_0002"], contrast_ids=["case_minus_control"])))
            rows = [dict.fromkeys(FIELDS, "0"), dict.fromkeys(FIELDS, "NaN")]
            for i, row in enumerate(rows):
                row.update(feature_id=truth[i]["feature"], contrast_id="case_minus_control",
                           input_scale="log2_methylation_odds", non_estimable=["false", "true"][i])
            rows[0]["ordinary_se"] = "1"

            def write_rows():
                with (received / "estimates.csv").open("w", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)

            write_rows()
            report = receive_case(fixture, received)
            self.assertEqual(report["rank_disagreements"], 0)
            self.assertEqual(report["v1_status"], "not_run")
            self.assertEqual(report["rows"][0]["absolute_coefficient_error"], 0)
            rows.reverse()
            write_rows()
            with self.assertRaisesRegex(ValueError, "family"):
                receive_case(fixture, received)

    def test_exact_float_identity_and_order(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, reference = root / 'source', root / 'reference'
            source.mkdir()
            reference.mkdir()
            original = 'row,s_1,s_2\nf_1,1.0000000000000002,NA\nf_2,-0,2\n'
            for name in ('input_log2.csv', 'design.csv', 'contrasts.csv'):
                (source / name).write_text(original)
                (reference / name).write_text(original)
            verify_reference_inputs(source, reference)
            for changed in (original.replace('1.0000000000000002', '1'),
                            original.replace('NA', '0'),
                            original.replace('-0', '0'),
                            original.replace('s_1,s_2', 's_2,s_1'),
                            original.replace('f_2,-0,2\n', '')):
                (reference / 'input_log2.csv').write_text(changed)
                with self.assertRaises(ValueError):
                    verify_reference_inputs(source, reference)
