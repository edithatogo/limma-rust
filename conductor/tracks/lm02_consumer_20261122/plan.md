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

### 9 December — verified native-hook repeat and bounded canonical R replay

The [actual installed-hook repeat](https://github.com/edithatogo/limma-rust/pull/9#issuecomment-7522375944) on prior candidate cd7931f944a625dc6572c8bed9e085e7399be6fe passed all 29 checks and 121 Rust tests per debug/release profile. Fourteen fixture/result/diagnostic members were byte-identical to the preceding run. Zero rank disagreements; 12 near-collinear nonzero sign disagreements remain, unchanged. Exact archive 16183811936, SHA256 cc2fdb0d23c3137a45e4f930f9c4cc3bab6a33ec0bb5dcd94931330e6b2adaea. No independent R comparison was run on that candidate.

Local exact archive retrieval remains blocked by DNS/access. Reuse the existing hash-pinned Debian 13 reference installer and version guard in a free hosted, ephemeral AMD64 container on this owned draft only. Reviewed [Debian official manifest](https://docker.debian.net/) for 13.8/trixie-20261123 (amd64 sha256:1c2fd3096624441883bc13fd646c376664b3ee8a990fde0f6246e567349512e9) and [Debian R core package metadata](https://packages.debian.org/trixie/r-base-core). Pin GCC/gfortran 14.2.0-19 and R core/dev 4.5.0-3; signed official Debian archive supplies test-only host libraries, with BLAS/LAPACK upstream version guard and complete resolved dpkg inventory, not a claim of a hermetic historical host. Existing exact five source archives retain their SHA256 requirements. No new core dependencies, secret, permissions, paid compute or new action. Bind only the public invented inputs and read-only reference scripts; compiled runtime remains ephemeral. Fail closed on unavailable packages, unexpected runtime or altered input, preserve actual logs and source/output identities. The R script now emits exact parsed matrix roundtrips, and the receiving comparator verifies row and column identities, binary64 equality including signed zero, and missingness before comparing the complete family with unchanged v1 bounds. Local red/green reproduction on exact previous comparator blob a1ebb111b2dbc5c939d432601a14aed78a575a90: red log SHA256 0af5abfe29ee04092ae63c9319cec61075171803de2072646ffaa794b73ace04; green log d21185adb315e390eadf2c33aa0a084b7ef4474866d12730aca67c466c6c1d05, one test passed (one-ULP change, NA/zero, signed zero, column order and missing row rejected). Corrected comparator local Git blob 07d97d3d1661c8260636a9f7e0a3acfb6438d35e. Actual hosted R execution and new current-head native hook/review remain required. Do not infer successful R parity or production admission from the staged workflow. No new tolerance policy.


### 10 December — bounded canonical arithmetic correction

The [executed diagnostic](../../../tests-validation/NEAR_ZERO_DIAGNOSTIC.md#10-december--executed-canonical-arithmetic-correction)
and [source-bound evidence](../../evidence/canonical-blas-rounding-2026-12-10.json)
retain the original 41/110 failed rows and actual norm-only 0/25,
norm-plus-inverse 0/5, and final 0/0 outcomes. Three independent native
red/green regressions cover canonical safe norm scaling, LAPACK triangular
inverse update order, and the existing per-gene mean refinement. Both complete
198-row families pass all 12 existing v1 numerical fields with zero rank
disagreements; 125 native debug tests pass. This batch used verified retained
independent canonical R outputs, without claiming a fresh R process.

A separate failed baseline audit found three yanked development-only serde
1.0.229 packages. Actual minimal resolution to 1.0.230 clears that audit and
preserves all four named output files byte for byte before numerical edits.
The baseline's local coverage ENOSPC and incomplete Strict receipt remain
failed evidence. Current-candidate full Strict, actual installed native hook,
independent review and hosted receiving still require their own integration
receipts. Source, tests and the upstream redistribution notice are staged for
that bounded review; original failures and fixed tolerances are retained.

The f64 mean helper and unblocked inverse do not establish general long-double
or large blocked-matrix identity. Final exact-rational nonzero sign
mismatches remain 1/13, matching the canonical oracle and separate from parity.
Keep the named producer's production acceptance, actual-device gate and
scientific admission open; no method-precision policy changed.

### 10 December — canonical runtime contract enforcement (in progress)

- [x] Enforce the source-owned canonical R/limma/statmod and actual BLAS/LAPACK
  binary identities before and after the existing bounded oracle invocation.
  Preserve observed mismatch records and all existing numerical files and bounds.
- [x] Execute the real canonical guard, its altered-observation negative controls,
  and a fresh oracle replay; compare all ten numerical/input-roundtrip files with
  the retained canonical source evidence. Session/process records are separately
  identified and need not have identical bytes.
- [ ] Receive independent review, current candidate Strict/installed-hook and
  scoped hosted reference replay before merging this implementation increment.

The authoritative named contract now distinguishes canonical parity, another
runtime's compatibility, and independently grounded mathematical accuracy.
Atlas's full-width R 4.5.2/limma 3.66.0 relative-t comparison remains unaccepted;
no numerical algorithm, fixture, tolerance, reference value, core dependency or
scientific admission is changed. This does not complete parent LM02 or LM01/LM03.

The [executed source-bound receipt](../../evidence/canonical-runtime-guard-2026-12-10.json)
records the actual canonical observation and nine altered-observation controls,
then a fresh oracle process. Both commands exited zero. All ten numerical and
input-roundtrip files match the original retained canonical SHA256 pins exactly;
the accepted runtime observation is identical before and after fitting. This is
fresh R evidence and does not imply a fresh Rust comparison or full-width pass.

### 19 December — inherited performance harness and fixed runner cohort

This bounded LM02 continuation makes `limma-core` the second independently
owned consumer of repository-standards F04's existing collector, paired
evaluator and authoritative research-envelope verifier. The producer pin,
verified script/schema/dependency bytes, frozen oracle recipe and protocol
live in [performance-harness.json](../../performance-harness.json). No new
core dependency, statistical implementation, tolerance or reference value is
introduced. Package naming remains `limma-core` / `limma_core`; the
`benchmark_named` example follows the existing Rust example convention.

The workload uses the existing `fit_named_contrasts` API with the independently
generated R 4.5.0 / limma 3.68.5 synthetic `complete` and `missing` corpora:
96 features, 12 samples, two contrasts and the entire named output family.
Each hosted block first replays the exact existing named-reference test with
unchanged field-specific bounds. Twenty-six recipe, comparator and fixture
files are bound by immutable Git blobs from the source revision in the pin.
The new example fits the complete family 64 times per command, retains all
192 output rows and every numerical field, and black-boxes each fit. The
preceding independent-reference test qualifies the core; the example tests
verify lossless output transport and non-estimable-row retention. The byte
oracle is the qualified Rust output, not a claim of byte-identical R formatting
or a fresh R process.

The [performance workflow](../../../.github/workflows/performance-qualification.yml)
assigns exactly six distinct standard hosted jobs, at most three concurrently,
with balanced first-arm order and no early stopping. Each job owns one block
per comparison; three measured repetitions and one warmup per arm remain one
pair. Complete and missing inputs, A/A, a declared 100 ms slowdown,
wrong-output and skipped-work controls are separate frozen comparisons.
Every command has a two-second deadline and 64 KiB stdout limit. The eight
comparison blocks reserve at most 128 seconds of timed child deadlines per
job, plus two bounded byte-oracle preflights and the existing reference check.
Each ordinary cohort retains the ceiling of six 15-minute jobs plus a 10-minute
receiving job. The prospective bounded schedule below adds an admission guard;
there is no paid runner, new secret or performance gate promotion.

The receiving job downloads only that workflow run attempt's block artifacts.
It re-executes the authoritative schema and local-artifact verification,
checks exact source/recipe/protocol/attempt/role inventories, and rejects
wrong, stale, altered or partial records. GitHub's actual run-attempt jobs
response is retained and must show six distinct completed job and runner IDs
matching the declared assignments. This observes separate hosted allocations;
it does not attest independence of the underlying physical machines.
Actual CPU/model/flags/microcode, architecture, kernel, runner-image version,
compiler, binary and shared-library identities remain separate runtime strata.
The existing evaluator still requires the predeclared six comparable usable
pairs. Split hardware, noise, failed output or insufficient blocks stay
inconclusive; no repetitions or failed jobs are silently promoted or removed.

Raw observations, full stdout artifacts, frozen plans, local verification
reports, source/runtime closures, independent-reference logs and provider
assignments are retained in immutable Actions artifacts named
`limma-performance-block-N-RUN-ATTEMPT` and
`limma-performance-cohort-RUN-ATTEMPT`. Thirty-day Actions retention is
temporary. Durable evidence must use Rare Venomics' existing trusted publisher
with immutable receiving/read-back receipts; this consumer adds no publisher,
credential or duplicate upload route.

Acceptance remains pending until the central verifier extension is received,
this consumer pin names that accepted revision, and the final combined LM
candidate passes actual installed-native-hook replay, full Strict,
independent review, the real six-job cohort and receiving-main validation.
The tests include changed/missing pins and recipe bytes, duplicate/nonfinite
JSON, unexpected paths, stale source/attempt identities, missing block
artifacts, partial envelope inventories, distinct hardware strata, actual
control failures and retained failed attempts. These checks qualify the
consumer boundary only. A/A and injected controls cannot establish speedup,
fresh canonical R parity, full-width numerical or masking acceptance,
production use, actual owner-device qualification, or LM03 scientific
admission. All earlier failure records and method-specific holds above remain.


### 19 December — prospective observation window and bounded collection

Status: implementation prepared; no future observation, completed window,
sustained maturity or durable publisher receipt is claimed. The central
producer pin remains owned by the integrator and must name its actually
received immutable revision before the measured cohort can succeed.

The existing six-block lane has one predeclared observation window:
**20 December 2026 00:00 UTC through 3 January 2027 00:00 UTC, end exclusive**.
It schedules one cohort daily at **03:17 UTC / 13:17 Australia/Brisbane**, on
20–31 December and 1–2 January: at most fourteen scheduled cohorts. At least
ten independently dated, qualified daily observations are necessary, and the
full fourteen-day calendar window must actually elapse. Ten runs today, ten
iterations in one job, a later rerun, or an earlier successful subset cannot
satisfy that condition.

The source-owned window policy is separate from the existing immutable
measurement protocol. No timing calculation, sign test, statistical threshold,
fixture, numeric tolerance or producer pin changes. Every daily cohort still
contains the same six provider-assigned blocks and all eight predeclared
complete/missing × normal/slowdown/wrong-output/skipped-work comparisons.

#### Admission and source identity

A three-minute standard hosted admission job records the full bounded provider
run inventory and the current run/attempt/source identity. For scheduled work,
only the earliest original attempt assigned to a UTC date can launch its six
blocks. Same-day duplicates, delayed work assigned to another date and
scheduled reruns are held. The code denies scheduled measurement outside the
fixed start/end timestamps regardless of the cron calendar. Ordinary PR,
push and explicit-dispatch qualifications remain enabled indefinitely and
separate from maturity days.

The maturity source anchor is the earliest provider-assigned scheduled run
inside the window, **including a failed run**. A missing initial artifact
does not select a later successful source as a replacement. The report binds
the actual source revision, producer-pin digest, measurement-protocol digest,
frozen-oracle closure and source closure. CPU/runtime context hashes remain
separate exactly as in the existing collector. Source, producer, protocol,
oracle or runtime drift holds the observation window; it never silently resets
the start date, pools hardware strata or manufactures a new baseline.

#### Assessment and failure accounting

The existing helper now has three operational subcommands in addition to
download/collect/aggregate:

    python scripts/performance_canary.py admit --output ADMISSION_DIRECTORY
    python scripts/performance_canary.py window-inventory --output HISTORY_DIRECTORY
    python scripts/performance_canary.py assess-window \
      --input HISTORY_DIRECTORY --output ASSESSMENT_DIRECTORY

The first two use the existing job token only for the owned repository's
bounded GitHub run inventory. The final command reads the retained inventory
and original cohort artifacts; it does not rerun a workload or implement
another timing/statistics engine. Its input layout is provider-runs.json and
run-RUN_ID/cohort.json for each provider observation.

The assessment retains all expected dates and every observed run/attempt. A
missing trigger, missing/expired artifact, failed/incomplete provider run,
changed six-block family, noisy/instrumented block, split hardware cohort,
wrong control outcome, incompatible receipt, source/runtime drift or repeated
day remains an explicit hold. Dates with unresolved holds do not count toward
the minimum ten, and unresolved missing/failure/drift/noise evidence still
prevents a completed-window disposition even if ten other dates qualify.
Nothing is dropped to meet the minimum.

A normal control requires the existing evaluator's full six-pair
within-budget signal; the declared slowdown requires its regression signal.
Wrong-output and skipped-work controls must retain all six rejected pairs
with the expected stdout-oracle mismatch. Additional spread/instrumentation
or incomplete-execution rejection is held. These are checks of the inherited
control dispositions, not new inference or a claim of useful optimization.

The resulting window-assessment.json records elapsed/pending/missing dates,
same-day repetitions, per-observation reasons, immutable closure drift,
qualified distinct days and the source anchor. The hosted CLI also records
its actual provider run, attempt, source revision and triggering event for
independent preservation checks. Even a completed observation
window keeps speedup, scientific admission, frontier certification,
acceptance authority and durable retention false. Existing LM01, canonical
runtime, full-width numerical and LM03 scientific holds remain independent.

#### End of collection, budget and rollback

GitHub cron has no year field, so calendar-limited entries are combined with
the fixed year-aware runtime gate. An assessment-only invocation at 03:17 UTC
on 3 January 2027 launches no measurement blocks. Its read-only maintenance
job fetches the finite window inventory and original cohort artifacts and
assesses the completed interval, including held or failed evidence. The
assessment is admitted only on that UTC date. A delayed event after the date
cannot reopen the measurement window or repeat annual artifact collection.

The workflow remains enabled for PR, push and explicit-dispatch qualification.
No job disables a workflow, writes repository code or requires Actions-write
permission. The existing ephemeral job token has read-only access to provider
runs and artifacts. There is no new secret, service, notification, issue,
publisher or branch-writing route.

The two cron patterns cover only 20–31 December and 1–3 January. After this
window, their future annual invocations perform the small admission check and
skip all measurement blocks, aggregation and final artifact collection. An
ordinary reviewed change must remove those expired calendar entries or
predeclare and receive a new prospective window. The workflow cannot extend
or reset its own window.

The maximum scheduled measurement work is fourteen cohorts × six
15-minute block ceilings plus fourteen 10-minute aggregation ceilings.
Admission is bounded to three minutes per scheduled event, with one
10-minute final assessment job during the declared terminal date. Standard
public GitHub-hosted runners and the existing concurrency limit are retained.
Provider scheduling can be delayed or dropped; the date guard prevents late
measurement, missing observations remain held, and a missing final assessment
is not claimed complete. See the official
[schedule semantics](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

Rollback is to stop this observation window, retain its failed and superseded
attempts, and restore the last received producer pin through reviewed Strict,
installed-native-hook and receiving checks. Altered source, runtime or method
requires a newly declared prospective window; the old evidence is never
relabelled or discarded.

All four small harness artifact classes request **thirty days of temporary
Actions retention**. This leaves sixteen calendar days beyond the declared
fourteen-day observation interval, avoiding expiry of the first cohort during
the final assessment. The source-owned window policy records this requested
retention. Previously produced artifacts keep their original provider expiry;
this change does not retrospectively extend them.

Delayed final assessment still requires every original cohort artifact.
Losing the earliest one cannot select a later source anchor or count the
remaining days as a completed window. Expired or unavailable artifacts retain
explicit holds. Thirty days is temporary provider storage, not durable
preservation. Durable retention remains unverified until the existing trusted
publisher receives the exact source-bound artifacts and returns immutable
read-back receipts, including the terminal assessment's own files.

Meaningful tests cover elapsed-time boundaries, a full fourteen-day case,
ten-days-only and same-day replay failures, missing dates/blocks/artifacts,
failed/rerun provider records, delayed assessment with a lost first artifact,
source/runtime/producer/oracle drift, noisy and wrong controls, provider
inventory bounds, finite scheduled admission and artifact loading failures.
Actual hosted Ruff/Pyright/coverage, full Strict,
installed-native-hook replay, six-block collection and receiving-main remain
required on the integrated candidate. These tests do not substitute invented
timestamps for observed elapsed maturity.

### 19 December — bounded package reconstruction and named receiving

- [~] Add actual package reconstruction and complete named receiving to the
  existing [Strict CI workflow](../../../.github/workflows/ci.yml).
- [ ] Receive current-candidate Strict/native-hook, package-job and independent
  review results, then record the actual receiving-main artifact identities.

The `Packaged named consumer` job uses Cargo's native packaging verification
with the existing Rust 1.95.0 compiler, locked dependencies and standard
Ubuntu 24.04 runner. After one locked dependency fetch, two separate clean
target directories each build and verify a `limma-core-0.1.0.crate` with
`cargo package --frozen`. Their source archives and member SHA-256 inventories
must be byte-identical. Each archive's VCS metadata must name the actual clean
checkout; separate source/index hashes and before/after checks bind that
claim to the observed source files.

Each reconstructed package executes the existing exact named independent-R
fixture test. The job requires one actual passing test, then builds the
existing `export_named` example from each reconstructed package. Complete and
missing cases preserve all rows, every CSV field and all metadata. Eight
byte comparisons check both files from both cases and both package builds
against a third, separately built source exporter. No new numerical oracle,
fixture, tolerance, core dependency or package name is introduced.

The job retains both original source archives, member/output/source hashes,
compiler and provider identities, command logs, comparison rows and the final
exit code for thirty days, including partial failed attempts. A success
statement is written only after every comparison and source-stability check
passes. Ordinary hosted receiving remains required; source inspection alone
does not establish execution.

This is package reconstruction and reproducible synthetic output evidence.
It does not publish to a registry or qualify bit-identical compiled binaries,
a real dependency/reference update, rollback, fresh R execution, speedup,
production use, owner devices or scientific admission. The inherited
performance pin, measurement workflow, fourteen-day observation calendar and
all existing maturity/stratum holds remain unchanged.
