# LM02 near-zero diagnostic (not a new tolerance contract)

**10 December update:** the bounded native correction now passes both complete canonical-reference families under the unchanged v1 bounds. The [executed correction below](#10-december--executed-canonical-arithmetic-correction) preserves every intermediate failure and the separate exact-rational limitations. Earlier sections record the original 9 December diagnostic plan.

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

## 10 December — executed canonical arithmetic correction

The [bounded evidence record](../conductor/evidence/canonical-blas-rounding-2026-12-10.json)
binds source files, the existing independent oracle and actual native execution.
The original diagnostic ZIP from [run 48099189166](https://github.com/edithatogo/limma-rust/actions/runs/48099189166)
was received as 84,821 bytes, SHA256
`21b1833af9bb2e4df125e04b9783918a5b1c4e7526de2e98a1dda3a2daf60f4c`,
with 40 unique CRC-valid members and all 24 fixture/native/R file pins verified.
Its actual canonical runtime was R 4.5.0, limma 3.68.5, statmod 1.5.2 and
BLAS/LAPACK library 3.12.1 (reported LAPACK version 3.12.0). This batch compared
fresh native Rust output with those retained independent R bytes; it did not
execute a fresh R process.

Three small arithmetic differences explained the observed parity failures:

1. `dnrm2` used a running-scale sum. The canonical BLAS uses the
   [three-accumulator safe-scaling algorithm](https://github.com/Reference-LAPACK/lapack/blob/6ec7f2bc4ecf4c4a93496aa2fa519575bc0e39ca/BLAS/SRC/dnrm2.f90).
   Even `[1, 2, 3]` differs by one ULP. Reproducing the canonical norm corrects
   the Householder reflectors, coefficients and relative-t failures.
2. `inv_upper` used an algebraically equivalent backward solve. The canonical
   [DTRTI2 column update followed by scaling](https://github.com/Reference-LAPACK/lapack/blob/6ec7f2bc4ecf4c4a93496aa2fa519575bc0e39ca/SRC/dtrti2.f)
   has a different floating-point order. Preserving that order corrects the
   remaining unscaled-standard-deviation differences in the tested designs.
3. The per-gene `lm.series` route used an unrefined sum divided by residual df.
   The hash-verified limma 3.68.5 source calls `mean(effects^2)`. Reusing the
   library's existing mean refinement corrects the residual-scale differences.

| Actual native stage | Balanced failed rows | Near-collinear failed rows |
|---|---:|---:|
| Original source, reproduced byte for byte | 41 | 110 |
| Canonical norm | 0 | 25 |
| Norm and inverse update order | 0 | 5 |
| Norm, inverse and per-gene mean refinement | 0 | 0 |

Each arithmetic correction has a native regression that failed before its
change and passed afterward. The compiled norm was also compared with the
actual native BLAS on 4,119 boundary and deterministic random vectors, with
zero value/classification mismatches. The complete native debug suite passed
125 tests with zero failures and zero ignored tests. Both complete 198-row
families now pass all 12 numerical fields (4,752 comparisons), preserve all
rows and non-estimable states, and have zero rank disagreements. Tolerances,
reference bytes, feature universe, eBayes family and per-contrast BH policy are
unchanged. No external BLAS, LAPACK or R runtime dependency was added.
[Reference-LAPACK's notice](../LICENSES/Reference-LAPACK.txt) accompanies the
adapted primitive arithmetic.

### Separate dependency and environment failures

The initial local full Strict attempt exposed three newly yanked development
packages: serde, serde_core and serde_derive 1.0.229. It found zero vulnerability
advisories. Actual Cargo resolution updates only those three lock entries to
non-yanked 1.0.230 and raises the existing development minimum accordingly.
Its MSRV 1.71 is within the existing pinned Rust 1.95.0 toolchain. The resulting
17-package audit passes with warnings denied. Both named files from each
family were byte-identical after this dependency-only update, before any
numerical correction.

The same baseline attempt exhausted the local workspace while compiling
coverage. Its original logs and incomplete receipt remain retained; it is a
failed attempt. Disposable owned build outputs were moved to a separate
filesystem. Complete current-candidate Strict, installed-hook execution,
independent review and hosted receiving are separate integration records; no
failed gate was waived.

### Precision and admission limits

The observed scope of this diagnostic is canonical parity for the two tested
small-design families. The reused mean helper accumulates and refines in f64;
it does not emulate arbitrary x86 R long-double accumulation. The inverse
follows unblocked DTRTI2; a large canonical DTRTRI call may choose blocked
arithmetic. There is no global bitwise-equivalence claim.

Canonical parity also leaves the exact-rational limitation visible. Final
nonzero exact-rational sign disagreements are **1 balanced and 13
near-collinear**, matching the recorded R behaviour; the original producer
had 0 and 12 respectively. Tiny-effect sign fidelity and exact-zero behaviour
therefore remain separate method-precision questions. No zero clamping,
new absolute t floor, tolerance relaxation or scientific admission follows
from the improved reference agreement. LM01 owner-device acceptance, LM02
production exchange and LM03 admission remain open.
