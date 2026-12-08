# LM02 near-zero diagnostic (not a new tolerance contract)

9 December 2026. [Rare Venomics #161 actual receiving and independent exact-rational audit](https://github.com/edithatogo/rare-venomics/pull/161#issuecomment-7520794350) established that all 780 reported relative-t failures in the latest 18/22-sample run correspond to mathematically zero case effects. [Prospective fixture handoff](https://github.com/edithatogo/rare-venomics/pull/161#issuecomment-7521117642) adds genuinely small signed effects, binary64 representability, scale and offset changes, missingness and a near-collinear design. 396 invented features total, 40 exact-zero estimable effects and 132 rank-deficient cases. Preserve the entire family and failures. The previous runtime was R 4.5.2/limma 3.66.0, not the producer's canonical R 4.5.0/limma 3.68.5/statmod 1.5.2.

The [generator](scripts/near_zero_fixture.py) is the corrected handoff generator; the independent exact ordinary OLS oracle uses rational arithmetic on binary64 inputs, not intended effects. The [comparator](scripts/compare_near_zero.py) reports ordinary coefficient/sign/SE and rank discrepancies; optional R comparison uses the existing v1 per-field thresholds and retains failures. This is a synthetic diagnostic, not a production parser, numerical kernel change, revised threshold, scientific admission or approval of a new runtime. The separate proposed [R runner](scripts/run_near_zero_reference.R) checks all three exact versions and rejects overwrite. Before accepting R results, additionally verify exact binary64 input round-trip and complete feature universe including nonestimable rows. No numerical comparison can be called passed until the actual R run exists.

Use the existing strict workflow and existing named exporter to generate the two fixed diagnostic cases; the workflow only runs this extra diagnostic when one of its source files changes, and stores outputs in a separate artifact. The original full v1 gate and existing goldens remain unchanged. A completed diagnostic may record numerical failures. No additional dependencies. The main branch is not protected at the latest observation; no settings changes, no merge. This is a draft candidate pending native-hook replay, CI, independent review and actual receiving. R/Rust execution was unavailable in the authoring environment; local standard-library synthetic comparator boundary checks passed for exact-zero failure behavior, finite/probability bounds, NaN/Inf handling and row reordering rejection; they are not backend execution evidence.

After actual producer export, reuse the exact [canonical reference provisioning recipe](FRESH_REFERENCE.md) on its supported Debian 13 amd64 environment. From a checkout at the verified producer revision:

```sh
python tests-validation/scripts/near_zero_fixture.py /absolute/new/fixtures
mkdir /absolute/new/received
for case in balanced near_collinear; do
  cargo run --locked --example export_named -- /absolute/new/fixtures/"$case" /absolute/new/received/"$case" log2_methylation_odds
done
bash tests-validation/scripts/install_reference_debian.sh /absolute/reference-runtime
R_LIBS_USER=/absolute/reference-runtime/library TZ=UTC LC_ALL=C \
  /absolute/reference-runtime/root/usr/bin/R --vanilla --slave \
  --file=tests-validation/scripts/run_near_zero_reference.R \
  --args /absolute/new/fixtures /absolute/new/R-reference
python tests-validation/scripts/compare_near_zero.py /absolute/new/fixtures /absolute/new/received /absolute/new/comparison.json --reference /absolute/new/R-reference
```

Retain complete fixture, native and oracle files, actual logs, versions and hashes, and all original v1 failures. Investigate conditioning and representability; do not choose an absolute t floor from observed mismatches. Any future versioned precision rule requires prospective independent qualification and separate Atlas receiving. LM01 actual-device and LM03 scientific gates remain open. No patient-level material.

## Bounded hosted canonical replay candidate

The owned diagnostic draft adds a single bounded replay step to the existing Strict job, after the actual native exporter. It uses the official Debian 13.8 amd64 manifest pinned in the workflow, verifies the existing exact reference source archives through the existing installer, and records the actual resolved host package inventory, compiler, linkage, runtime and package versions. No application/runtime dependency is introduced. The test-only Debian environment is not assumed hermetic or equivalent to the original device. The R replay emits parsed input matrices and the comparator rejects any identity, binary64 or missingness discrepancy before comparison. Preserve the original native-only diagnostic and complete R comparison separately, including failure logs; no revised tolerance or acceptance is implied. The step is restricted to this draft's owner repository and branch. Require actual hosted receipt and fresh independent review.
