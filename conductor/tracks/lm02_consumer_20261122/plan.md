# LM02 plan

Status: in progress. The completed [LM02a bounded increment](../../archive/lm02a_fixture_identity_20261122/index.md) supplies fixture identifier hygiene and fresh named alignment. [LM02b](../../archive/lm02b_named_consumer_20261122/plan.md) accepts and archives named v1 and the synthetic producer after strict verification and peer review. Publication through [Limma PR #6](https://github.com/edithatogo/limma-rust/pull/6) and actual immutable-pin receiving through [Atlas PR #10](https://github.com/edithatogo/rare-omics-atlas/pull/10) are complete. The [accepted Atlas receipt](https://github.com/edithatogo/rare-omics-atlas/blob/4162111f38e63ca21d811d7df2e628239297bc8d/research/qualification/contracts-hooks-2026-11-23.md) records the exact producer pin, three synthetic exchanges and 34/34 strict checks passing. Historical sample provenance, production consumption, broader exchange and device/scientific admission remain open.

## Execution order and current scope

| ID | Input and exact work | Required output/check | Prerequisite |
|---|---|---|---|
| LM02-1 | Read the atlas T07 selected-consumer request and `src/lib.rs`, `fit`, `contrasts`, `ebayes`, `toptable`; name the real caller and supported entry points | Small versioned input/output contract with identifiers, column-major float64 order, units, shapes, design/contrast names, missingness/errors and actual moderated SE | Completed LM01a/LM02a; strict code baseline |
| LM02-2 | Map the seven historical positional cases to available source provenance; choose explicit exclusion from named-identity claims if names cannot be recovered | Provenance table and named owner/revisit condition; historical numerical reference values unchanged | LM02-1 |
| LM02-3 | Add only missing tests for the chosen production boundary in the existing harness: reorder/duplicate/missing IDs, invalid dimensions/design, all-missing/zero-df/rank-loss outputs | New tests fail before the boundary fix for the stated reason; retain the failing command/result | LM02-1; LM02-2 if relying on historical names |
| LM02-4 | Implement one thin validation/export boundary; preserve `sqrt(s2_post) * stdev_unscaled` and place storage/ontology work in the atlas | New regressions pass; `uv run --locked python scripts/verify.py` passes without changed goldens/tolerances or unneeded dependencies | LM02-3 |
| LM02-5 | Round-trip the actual atlas consumer's chosen exchange format using synthetic named data and run its own acceptance command | Exact adapter/schema revision, float64 and nonfinite preservation, order checks, dependency/build impact and rollback; receiving acknowledgement in the coordinating lane | LM02-4 |
| LM02-6 | Review all prior receipts and update both repositories' dispositions | Bounded consumer accept/return; LM01 device and LM03 scientific admission remain separately visible | LM02-5 |

LM02b supplies the selected narrow LM02-1/3/4 implementation, using only the
fresh named independent references. LM02-5 is complete for the actual pinned
synthetic exchange, and LM02-6 accepts that bounded receiving result. Production
boundaries and their demonstrated test requirements remain parent-track work.
LM02-2 historical provenance remains open but does not block an increment that
explicitly excludes historical named claims. LM01 device provisioning may progress
independently; device acceptance remains mandatory before advertising the atlas
production backend. LM03 scientific admission is also separate.

## Phase 1 — Specify and test the boundary

- [x] Task: Confirm the cloud numerical baseline and completed [LM01a fresh-reference milestone](../../archive/lm01a_reference_20261122/index.md).
- [x] Task: Select Atlas `scripts/qualify_limma.py` as the actual bounded synthetic qualification caller; production ingestion remains separate.
- [x] Task: Specify the supported v1 entry point, ordered input/output schema and error/missingness contract in the canonical [contract](../../../docs/named-consumer-v1.md).
- [x] Task: Reproduce ambiguous fixture identifiers and add strict fresh named-alignment negatives in LM02a.
- [~] Task: Write remaining supported production-interface cases for demonstrated consumer gaps; LM02b provider tests pass for the bounded v1 domain.
- [x] Task: Review the smallest bounded fixture change; preserve the seven historical positional cases without asserting named sample qualification.
- [~] Task: Phase checkpoint — the bounded synthetic consumer boundary is agreed and received; production scope and required historical provenance evidence remain open.

## Phase 2 — Minimal implementation and acceptance

- [x] Task: Reuse the shared reader for unique/nonempty axes and one strict fresh named-input helper.
- [ ] Task: Resolve historical sample-identity/provenance requirements before using the seven positional cases to claim named consumer qualification.
- [~] Task: Implement only required validation/export additions, keeping storage outside the core; named v1 producer and pinned synthetic receiving are accepted, while production boundaries remain pending here.
- [x] Task: Run LM02a targeted checks and existing full reference suites; retain [source and reference integrity](../../evidence/fixture-identity-2026-11-22/integrity-after.json) and [accepted review](../../evidence/fixture-identity-2026-11-22/independent-ponytail-review.md).
- [x] Task: Execute the actual bounded synthetic consumer round trip and record its schema, dependency impact, outcomes, and rollback; accepted in the pinned Atlas receipt above.
- [~] Task: Phase verification and checkpoint — the bounded named synthetic contract passes at the pinned producer source; production-interface acceptance and historical provenance remain open.

The separate official owner-device runner gate in [LM01](../lm01_baseline_20261122/index.md) remains required before atlas production-backend admission. Cloud harness checks do not close it.

### 9 December — near-zero producer diagnostic (in progress)

Receive Atlas's [exact-rational discrepancy audit](https://github.com/edithatogo/rare-venomics/pull/161#issuecomment-7520794350). [Prospective diagnostic](../../../tests-validation/NEAR_ZERO_DIAGNOSTIC.md) uses the current named exporter, exact binary64 ordinary OLS reference and the canonical independently pinned R runtime. Preserve entire feature families, historical v1 failures and rank/nonfinite dispositions. No new numerical tolerance, method or production acceptance. Actual producer run, independent R oracle, comparison and prospective precision decision remain open; keep LM01 device, LM02 production exchange and LM03 scientific gates distinct. The draft is API-staged only; require actual installed-hook replay before integration.

### 9 December — observed developer-dependency audit failure

The [first draft Strict run](https://github.com/edithatogo/limma-rust/actions/runs/48090401510) at candidate `7ddd81b5d77dd67b7e7ffc04c69f96b8b2a66d17` failed before the new named diagnostic ran. Artifact `16180159647` (153873 B, SHA256 `c8fa7f42e66ee431101b1b8ac7bff380d2600c3f973a8ed05c3e79da3ed059ca`, 35 unique CRC-valid members) records three RustSec findings in the existing development-only serde_json 1.0.151: RUSTSEC-2026-0659 (patched >=1.0.156), RUSTSEC-2026-0650 and RUSTSEC-2026-0649 (patched >=1.0.157). Select minimum common fixed 1.0.157. [Upstream manifest](https://github.com/serde-rs/json/blob/v1.0.157/Cargo.toml) and official crates.io-index entry (blob `eb18e890dd6a80c3ceba2557f9051641a1e45b30`) agree on the version/MSRV 1.71, MIT OR Apache-2.0 licence, unchanged required dependency constraints and default std feature. New optional preserve_order dependency foldhash is not enabled by this crate. Existing locked versions meet all required constraints; only serde_json lock entry version and published checksum `debc07d7854b58dfc9e9b75c1ed833dbc8fa7e5a1458fc0c7e33d217567eb9cc` change; minimum dev requirement raised to 1.0.157. No new resolved dependency, numerical kernel, tolerance or audit exception. The full dependency update is API-staged from registry evidence, not generated with local Cargo (unavailable); require actual `cargo metadata --locked`, dependency audit, full Strict, native-hook replay, exact-head review and diagnostic execution. Original failure retained. Do not merge until actual verification. Canonical R runtime also unavailable locally: Debian 13/GCC 14 identified, but exact package downloads fail DNS/access. Do not substitute another R version or claim reference execution.

### 9 December — actual corrected native diagnostic

[Observed receiving receipt](../../evidence/near-zero-native-2026-12-09.json): second run 48092208580 at candidate `f6598735c34868eb4d62c15e564e07e85a4c624c` passed all 29 Strict checks, 121 Rust tests per debug/release profile, 25 Python harness tests, two diagnostic boundary tests, privacy and Codecov. Actual locked dependency metadata and audit passed, no vulnerabilities or ignored advisories. The 396-row named diagnostic preserves all rows, matches rank/estimability on every row, and finds 12 nonzero sign disagreements in the near-collinear design (0 balanced). Exact-zero coefficient errors up to 4.658314012306874e-11 / 1.1915102032800107e-7; retain all numerical observations. Independent ordinary OLS audit is not R eBayes equivalence. Full fixture/native files remain in exact artifact 16180459904 (expires 22 December 2026 UTC); durable output publication requires reviewed retention and immutable readback. Canonical R packages still unavailable in the authoring environment. Do not set a tolerance from these observations.

This candidate's ordinary hosted Strict run did not execute the installed native hook. Reuse the Atlas current-base replay pattern in the existing producer Strict job, with Limma's own pinned central scanner and tracked hook. Perform one actual staged commit and use its full Strict receipt (rather than duplicating the same checks); retain both pre-existing failure and ordinary successful CI. Hosted hook replay is not owner-device evidence. Fresh exact-head checks and review remain mandatory. Main protection remains absent; draft stays unmerged. No numerical changes or production admission.
