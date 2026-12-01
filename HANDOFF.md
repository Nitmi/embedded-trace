# Embedded Trace handoff

Read this file and AGENTS.md before a new task. The active workspace HANDOFF.md
and desktop development plan track cross-repository progress.

2026-12-01 local 0.23 PDM integration. PDM has two additional fixed PCM
references, so saved timeline validation admits eleven references for that
profile. The import still binds exact PCM bytes and monitor/guest spans.
The initial test wrapper needed an existing basetemp parent. Evidence root
is D:/Code/tmp/hil-trace-pdm-0230-20261201.

2026-11-30 local 0.22 CLOCK integration uses clock_simulation.py. The initial
name collided with the existing timestamp module, and the first rename
left two timestamp imports in the new module. The original clock.py is
byte-identical to its prior Git blob. Filtered summaries include both the
recorded status and capture outcome. The 0.17 Sim wheel also supports
earlier profiles, so negative version fixtures use unselected versions.
Qualification records are in D:/Code/tmp/hil-trace-clock-0220-20261130.

2026-11-20 local0.21 ECB integration on feat/ecb-simulation-evidence.
New ecb.py ->30 runtime files (23 modules/7 schemas). Preserve32 uint32 model
fields, exact16-byte ciphertext strings and ordered raw spans. Model spans
allow16KiB for32 fields with4 lifecycle INFO lines each; guest spans remain256B.
No native policy replay/AES computation/security qualification. Reuse13 sealed
Sim results; full regressions/installed qualification in progress at
D:/Code/tmp/hil-trace-ecb-0210-20261120. No hardware or publication/Toolkit changes.
Final receipts remain external to the source-bound commit. Initial sibling test
import retained ecb_dma suffix; corrected to ecb, original failure retained.

Current local0.20 on feat/uarte-dma-simulation-evidence adds uarte_dma.py,
29 runtime files (22 modules/7 schemas). Preserve all12 paused numeric fields
and raw guest word/amount/guard spans, descriptor fault markers and native
failures/unknowns. Representation checking is not native policy replay.
Allow at most4 exact lifecycle INFO lines per field within4096-byte model spans.
Full/filter/empty/Markdown/moved views retain original source conclusions.
HIL0.20 support covers saved instrument/waveform/load/thermal domains; shared
load/thermal bytes must remain identical between repositories.
Evidence D:/Code/tmp/hil-trace-uarte-dma-0200-20261104; qualification in progress.
No publication, Toolkit/plugin/lock changes, native execution by Trace or hardware.

Initial lint caught two overlong test-fixture lines; split comment/bytes without
altering evidence. A no-op README patch guessed the wrong title and applied
nothing; append only using observed context. Keep the original command receipts.

Current local0.19 on feat/ppi-simulation-evidence adds ppi.py:28 runtime files
(21 modules/7 schemas). PPI representation validation binds14 numeric register
fields per model span and raw A/B/sentinel samples. Native Sim policy remains
authoritative, including failed nominal regressions and unknown fault effects.
Allow at most4 exact lifecycle INFO lines before each register value within
4096-byte spans. Retain source conclusions through full/filter/empty/Markdown
and relocated views; never claim physical timing or event alignment.
Explicit0.19 HIL producer support preserves all saved instrument domains.
Shared load/thermal files must remain byte-identical across repositories.
Local qualification: D:/Code/tmp/hil-trace-ppi-0190-20261104. No publication,
Toolkit/lock/plugin change, runtime execution by Trace or physical access.

Python3.11/3.13 each707 tests pass/two existing platform skips; both isolated
installed smokes verify28 runtime files/138 CLI commands. Initial focused
negative test assigned an already-equal sample value; XOR now proves mutation.
Ruff caught an overlong UART f-string; split literals without changing bytes.
Preserve original failed checks. Package smoke under -I requires explicit
scripts path/runpy bootstrap; release inventory must require ppi.py at0.19,
reject missing/new modules at older versions, and preserve zero runtime deps.
Windows rg uses -g filters rather than literal wildcard filename arguments.

Current local0.18 on feat/gpiote-simulation-evidence adds gpiote.py and a27-file
runtime inventory (20 modules/7 schemas). The separate GPIOTE schema records
three event bits, INTEN, three CONFIG and two GPIO IN values per paused snapshot,
plus pin_level in guest ISR samples. Raw spans bind all nine numeric fields.
Allow at most4 exact machine lifecycle INFO lines before each value; retain
those bytes, bounded4096B per model span. Unknowns and failed native outcomes
stay unchanged across full/filter/empty/Markdown views. This is representation
validation, never native firmware-policy replay or physical qualification.
Keep0.17 EGU and earlier versions explicit, and permit0.18 HIL producers for
saved instrument domains. Shared load/thermal bytes must remain identical.
Local evidence D:/Code/tmp/hil-trace-gpiote-0180-20261103; no publication,
Toolkit/lock/plugin change or device access is included in this phase.

Pre-commit checks: Python3.11/3.13 each673 passed/two existing platform skips;
Ruff/format/offline lock and both installed smoke checks pass. The lock audit
caught Ruff's accidentally replaced version; restore original dependency bytes.
For scripts/package_smoke.py under Python -I, use the reviewed explicit scripts
path/runpy bootstrap so instrument_smoke resolves. The first wrapper failed
before creating output; preserve that failure and resume only incomplete steps.

Current local0.17 on feat/egu-simulation-evidence adds offline EGU views;
the local0.16 RTC notes below remain history. Read the EGU section in
docs/simulation.md before changing this path.

- egu.py validates saved structure and exact raw byte spans, never native firmware
  policy. Preserve failed/unknown outcomes and false physical/PPI qualifications
  across full, filtered, empty and Markdown views. No runtime execution is added.
- Each observation has5 numeric fields. Up to4 exact Renode lifecycle INFO lines
  may precede each value; retain them in the original span (bounded2048 bytes).
  Unrelated logs, missing values, false indices and rehashed contradictions fail.
- Release0.17 adds egu.py:26 runtime files (19 modules/7 schemas); older releases
  still reject it. New and legacy producer versions remain explicit in readers.
- The first focused run caught a test fixture accidentally changed to fault
  stimulus_index=18 during mechanical adaptation. Correct production validation
  rejected it; restore fixture index4. Keep the original failed run as history.
- Dual-Python full suites/static checks pass; installed joint qualification is
  tracked in D:/Code/tmp/hil-trace-egu-0170-20261103. Candidates are local only.
- Final installed qualification: each Python has7 suites/72 CLI checks/9 native
  attempts;14 EGU sources retain216 model spans/84 guest samples/4 fault markers.
  Wrong BUILD preserves model observations while guest parsing remains failed.
  Both relocated native evidence sets pass offline inspection without original
  runtime/firmware access; full/sample/empty/Markdown views retain source outcomes.
- Final Trace tests each639 passed/two existing platform skips. Both cold smokes
  verify26 runtime files and138 CLI commands;16 old instrument-domain HIL0.17
  compatibility cases pass. Shared load/thermal protocol bytes stay identical.
- Warm installed Python3.13 normal-pair correlate/inspect medians8.25/4.26ms;
  Python peaks411473/307598B. One warmup/seven timings/separate allocation capture,
  no subprocess/network, and saved views may open only their moved timeline.
  Not RSS, cold IO, startup or SLA. Final parallel Sim candidate d42d0f2 fixes
  shared Renode history; initial failed controls remain preserved as history.

Current local0.16 on feat/rtc-simulation-evidence adds explicit RTC evidence views.
Read docs/simulation.md#rtc-evidence-in-local-0160 first. The0.15 notes below
remain historical. Runtime stays offline, standard-library-only and device-free.

- rtc.py binds sim0.11 RTC plan/report/profile, script/fault/clock, bounded native
  declarations, false qualifications, errors and unknowns. No native firmware
  policy is replayed. Failed captures remain failed through successful queries.
- Model register spans, ordered counter/event/next-compare/prescaler/vector UART
  spans and a separate fault marker retain offsets/base64/SHA-256. Validate
  representations/bounds before filtering. Saved views reopen no original inputs.
  LFCLK, overflow/wrap, PPI and sleep/power/physical timing stay outside coverage.
- Exact runtime release inventory grows to25 files at0.16 (18 modules/7 schemas).
  Package smoke and source-bound release validation both admit the new module;
  older releases still reject it. Record its hash in the final candidate, without
  treating local hashes as attestation/authenticity.
- Two independent installed pairs pass RTC7 suites/72 CLIs/9 native attempts per
  Python, zero retries, complete cleanup;14 RTC sources preserve48 model spans,
  68 UART samples and4 fault markers. Full/sample/empty/Markdown/moved views and
  rehashed contradiction rejection pass.16 old-domain HIL0.16 compatibility cases
  pass; shared load/thermal protocol files remain byte-identical to HIL.
- Final Python3.11/3.13 each609 tests passed/two existing platform skips,
  including new0.16 exact release-inventory positive/missing/old-version cases.
  Ruff/format/offline lock/diff pass; each installed package smoke verifies25
  runtime files and138 CLI commands, without new runtime dependencies.
- Warm Python3.13 normal-pair correlate/inspect medians6.83/3.16ms; Python
  allocation peaks360539/244708B. One warmup/seven timings/separate allocation
  capture under no-process/no-network/source-reopen guards. Not startup/RSS/SLA.
- Evidence D:/Code/tmp/hil-trace-rtc-0160-20261030; final test/build/candidate
  receipts and sealed report tracked there plus desktop/global handoff. Native
  attempts completed once; no repeat to correct auxiliary audit assumptions.
- Above installed counts/performance describe the initial CRLF qualification.
  Final source build requires LF bytes equal to Git. After proven newline-only
  normalization, final wheels receive independent cold/matrix qualification;
  retain old captures and distinguish hashes. release.py must explicitly admit
  rtc.py at0.16 and reject it on older versions; three release tests cover this.
- Pitfalls: keep raw long regex/string literals split for Ruff; apply_patch
  multi-file failure is atomic, so verify corrected files before rerunning a
  check. Development helper copies need explicit UTF-8. RTC BUILD rejection
  precedes sample parsing (zero samples), even though model spans remain.
  Retain host-side failures separately from emulator/firmware failures.
- No public write or Toolkit/locks/PATH/plugin/hardware change. Next prepare
  joint sim0.11/HIL0.16/Trace0.16 release materials from clean qualified commits.

Current local0.15 on feat/watchdog-simulation-evidence adds watchdog evidence.
The0.14 SPI notes below are published history. Read the watchdog section in
docs/simulation.md before modifying the bounded representation checks.

- Bind sim-runner0.10 watchdog schema/profile, plan/script/fault/clock and native
  verdict/errors/unknowns. Preserve four model snapshots, guest boot/sample data,
  raw reset and callback evidence. Imported/queried success is not test success.
  No second native watchdog policy or physical-clock inference belongs here.
- Every view validates before filtering. A moved timeline retains model/reset/
  sample spans and global outcomes even on an empty page; it needs no original
  runtime. Validate bounded numeric fields and exact raw byte/hash declarations.
  Sample spans must be dicts before accessing .get; malformed types fail cleanly.
- Python3.11/3.13 each585 passed/two existing platform skips; Ruff/format/offline
  lock/diff pass. Added21 watchdog tests include rehashed contradictions and null
  timeout evidence. Final cold smokes each138 CLI/24 package files. Joint pairs
  verify65 non-RECORD files, with shared load/thermal kernels identical to HIL.
- Both installed matrices:7 suites/72 CLI/9 actual simulations, zero retries.
  14 watchdog sources preserve48 model spans,2 reset/callback pairs and148 UART
  sample spans. Normal/mixed pass; both injected faults/wrong BUILD/timeout
  fail-stop; preflight rejects before backend. Four normal UARTs equal sim0.10.
  HIL0.15 saved instrument compatibility16 cases passes without device/SDK calls.
- InstalledPy3.13 warm one+seven: normal two-source import9.11ms/410455 peakB;
  inspect4.74ms/334093B, sample4.71ms/334093B, empty4.77ms/334093B. Feed-stop
  inspect2.25ms/145474B; timeout0.60ms/44223B. Not RSS/startup/cold-I/O/SLA.
  Process/network and source reopening guards apply to the measured view path.
- Retained development findings: E501 long strings, test-only render/report alias
  and a premature offline performance read were corrected; no native case was
  retried. A span-type guard changed Trace after initial packaging, so only the
  final rebuilt/reinstalled wheel and final cold-smoke receipts are authoritative.
- Evidence D:/Code/tmp/hil-trace-watchdog-0150-20261030;299 protected files and raw
  persistent PATH values/types unchanged. Local only; no release/tag/provenance.
  Toolkit/plugin0.37 and station/locks/PATH unchanged. Next prepare the three
  watchdog component releases. Model completeness, physical timing/reset and
  low-power qualification remain false. Do not repeat completed native matrices.

Current local0.14 on feat/spi-simulation-evidence adds explicit SPI evidence.
The0.13.1 reader patch below is historical and already published.
Read docs/simulation.md#spi-evidence-in-local-0140 before changing this path.

- Bind sim-runner0.9 schema/profile, plan/script/fault/clock and preserve native
  raw16-bit words/signed Q4, errors, unknown/null effects and four model spans.
  The separate spi_frame_slip_span binds the exact returned byte and ordering;
  decimal-to-Q4 comparison checks saved representation, not sensor calibration
  or native regression policy. Keep old I2C fields and producer versions intact.
- Every view validates complete input before filtering; full/sample/empty and
  Markdown retain global failures/coverage, and reopen only the saved timeline.
  The frame-slip monitor consumes one model byte, not an electrical fault.
  Physical timing/accuracy/SPI electrical and complete model coverage stay false.
- Python3.11/3.13 each564 passed/two existing platform skips; Ruff/format/lock/
  diff checks pass. Added27 cases cover signed data, raw spans/slip/nulls, old
  inputs and contradictions. Each cold smoke138 CLI checks/24 package files;
  joint installed pairs verify65 non-RECORD payloads across both components.
- Each of two matrices7 suites/72 CLI/9 actual native simulations, zero retries.
  Normal/mixed pass; frozen/slip/wrong BUILD/timeout fail-stop and preflight
  rejection preserve native outcomes.14 SPI sources/48 model spans/2 slip spans
  independently audited. Four normal UARTs equal the accepted sim0.9 fixture.
  Current HIL0.14 producer -> Trace0.14 saved instrument checks16 cases. Shared
  load/thermal kernels match HIL byte-for-byte. No hardware or lab SDK runs.
- InstalledPy3.13 warm one+seven: normal two-source import7.46ms/387211 peakB;
  inspect4.03ms/292667B, samples4.10ms/292714B, empty3.86ms/292507B.
  Frozen inspect2.11ms/151199B; timeout0.56ms/43198B. Not RSS/startup/cold IO/SLA.
  Network/process and original-source view reopening guards are enabled.
- Pitfalls: explicit source imports are needed in reused dev environments;
  installed checks use independent -I prefixes and exact wheel-byte verification.
  Compatibility helper used the wrong HIL identity key and nonexistent cleanup
  fixture; corrected to producer_version and cleanup-unknown. Original errors
  retained and only matching completed argv/exit/raw hashes reused, no native
  attempt repeated. Evidence root D:\Code\tmp\hil-trace-spi-0140-20261030.
- 273 protected files unchanged; Toolkit0.36.1/plugin/station/locks/PATH untouched.
  Local unsigned/unpublished candidates only. Next prepare the three-component
  release and Toolkit integration, without replaying completed native matrices.

Current local 0.13.1 on fix/bounded-read-allocation reduces temporary read
allocation. The 0.13.0 source below is historical and already published.

- Opened-file size is an allocation hint only. An EOF probe and bounded chunks
  handle growth/short reads without truncation, preserve the limit+1 check and
  hash all accepted bytes. Stable input storage scales with actual size; growth
  fallback can temporarily retain roughly twice the bytes plus chunk overhead.
  Query still validates the complete document before selecting any page.
- Both Python 3.11/3.13: 537 passed, two existing platform skips; Ruff and format
  pass. Each independent installed-wheel smoke passes 138 CLI checks and verifies
  24 package payload files. Forty-three added cases cover exact/empty/overflow,
  stale size hints, short reads, multi-chunk growth, tail hashes and allocations.
- Reader-only before/after comparisons preserve all 16 result hashes per Python,
  including frozen/timeout and empty views, under network/process/write/source
  reopening guards. Warm CPython3.13 normal inspect: 12.12 -> 3.83 ms and
  67,118,275 -> 287,730 Python peak bytes; 1 KiB read: 67,118,235 -> 11,095 B.
  These are local in-process observations, not RSS/startup/cold IO or an SLA.
  See docs/performance.md and D:\Code\tmp\trace-read-allocation-20261029.
- Development pitfalls: Windows default text encoding is GBK; read UTF-8 control
  JSON explicitly. Helpers save captured stdout only after subprocess completion.
  Source tests must explicitly select src: the reusable dev environments also
  contain older installed wheels. The initial red allocation check used that
  old wheel; the separate two-Python source baselines establish the exact before.
  Keep isolated source imports explicit and retain the original command logs.
- This is a local, unsigned/unpublished patch candidate. No hardware, emulator,
  native capture, Toolkit/plugin/station/lock/PATH or public resource changes.
  The user separately reported actual Toolkit0.36 loading/static acceptance
  passed; do not rerun those checks or interpret them as physical verification.

Current local0.13 on feat/sensor-simulation-evidence adds native sensor views;
0.12 below is historical and already published. Read docs/simulation.md#sensor-evidence.

- Explicitly bind0.8 sensor schema/profile, fixed native plan/script/fault/clock,
  then preserve complete bounded assertions, failures, unknown effect/nulls and
  four raw stdout spans. Raw offsets/length/hash come from native metadata;
  import checks exact records including final newline and signed negative values.
  Views use only the self-contained timeline. No temperature/readiness policy is
  replayed, and recorded failed values are retained rather than reclassified.
- Coverage/physical timing/accuracy/I2C electrical flags remain false. Requested
  RunFor boundaries, guest250kHz TIMER0 IRQ captures and whole host UART windows
  stay distinct. Empty/sample queries retain all source context and failed verdicts.
  Shared load/thermal protocol bytes match HIL; explicit producer lists/schemas
  accept0.13 without removing older versions. Runtime stays independent stdlib.
- Py3.11/3.13 each494 passed/two platform skips; bare-pytest sensor/release66 passed
  each. Both independent cold smokes138 CLI/24 package files; joint installed
  pairs each65 matching non-RECORD payload files. Seven suites per Python cover
  eighteen actual native attempts total with zero retries, mixed old profiles,
  fail-stop/null timeout and preflight rejection. Fourteen sensor sources retain
  forty-eight exact raw spans; all views and rehashed summary tamper checks pass.
- Development wrapper errors involved -I excluding the neighboring smoke helper,
  duplicate HIL/Trace inspect capture names, capture_outcomes mapping and absent
  timeout uart.bin. Preserve failed wrapper records; reuse recorded matching argv,
  actual exit and completed capture after correction. No native run was retried.
- InstalledPy3.13 warm one+seven: normal two-source import30.04ms, inspect19.28ms,
  sample18.51ms/empty19.89ms; frozen import18.86ms/views~17-18ms, timeout import
  16.78ms/views~16-18ms. Python peaks~8.7MB import/~67.1MB views; existing bounded
  read(limit+1) temporarily allocates the64MiB document limit even for tiny files.
  This is measured cost, not RSS/startup/cold-I/O/SLA. Optimize the common reader
  separately with boundary tests if needed; never skip full verification for a page.
  Audit hooks blocked network/process starts and original-file view reopening.
- Evidence D:\Code\tmp\hil-trace-sensor-0130-20261029;304 protected files unchanged.
  No real sensor/board access or formal Toolkit/station/plugin/lock update. Local
  candidate0.13 is unsigned/unpublished; next prepare three-component release and
  formal Toolkit integration, without marking local artifacts published.

Current local0.12 on feat/offline-thermal-evidence adds independent thermal
inspect/query/report. Published0.11 is029233a8; older local/unpublished wording
below is historical. Read docs/thermal.md. The stdlib thermal_protocol.py and
load_protocol.py stay byte-identical with HIL, without either runtime importing
the other or lab. No native temperature conversion, JUnit reconstruction, camera,
helper, network or executable access belongs in this view.

- Validate the whole embedded source inventory and recorded native/HIL projection
  before any check/status/page filter. Passing-only and empty pages retain full
  global failed verdict/JUnit counts, unknown cleanup and source error context.
  Keep raw frame/control/telemetry/ROI/mask/trend evidence and false measurement,
  calibration, identity, scene, physical clock and junction-temperature claims.
- Native verification and HIL XML checking are recorded historical/unsigned data.
  native_recomputed_now/native_temperature_conversion_performed and
  hil_import_checks_reperformed remain false. Hashes authenticate no execution.
  Thermal stays outside the host-time timeline. Maxima can move between pixels;
  no tracked-point heating rate, UTC alignment or causality is inferred.
- Native mean consistency permits one adjacent binary float around recorded
  min/max because fsum/division can round there. Exact user bounds/comparisons
  remain unchanged. Keep whole report checks and tamper rejection intact.
- Python3.11/3.13 full470 passed/two platform skips each; final bare-pytest thermal/
  release focused71 passed each. Independent cold install138 CLI/24 package files
  each. Joint actual wheels processed26 cases each, including current lab0.11
  native digital/load, unchanged legacy producer0.8, all11 thermal cases, and a
  current SDS waveform many-file case. No physical device/SDK/simulator accessed.
- First Trace3.11 cold smoke was interrupted by its outer600s watchdog in an old
  digital report step. Exact host cause remains unconfirmed. The same installed
  step succeeded once in0.357s, and a unique new isolated full cold run passed.
  Retain the failed directory and original stderr; never count it as passed or
  weaken product timeouts. A joint wrapper also confused digital selected_count
  with thermal/load selected_checks. Keep actual recorded argv/exit/hash when
  reusing completed offline operations after a wrapper-only correction.
- InstalledPy3.13 warm medians:3-frame/two-check2.17MB bundle, full passing/empty
  views43.35/44.22ms;8-frame/eight-check5.72MB,103.20/103.55ms. Python allocation
  peak33.56MB comes from bounded read(maximum+1), not just selected rows. No RSS,
  process startup, cold-I/O, worst-case or SLA claim. Network/process starts were
  blocked. Bundle32MiB/depth32, original sources16MiB/101files; Markdown1MiB with
  8192-character inert previews plus full untruncated global counts.
- Keep thermal.py/thermal_protocol.py/schema in exact release and installed
  inventories (24 package files,17 modules/seven schemas). fixtures.zip contains
  eleven native synthetic bundles, not private or physical camera evidence;
  preserve its raw bytes with -text. Evidence:
  D:\Code\tmp\hil-trace-thermal-0120-20261028.

Release CI found that tests/test_load.py imported scripts as a package, relying
on `python -m pytest` putting the checkout on sys.path. The CI `pytest` launcher
does not guarantee this. Reuse test_release's explicit file-loaded release
module instead of changing sys.path, the runtime or the CI entry point. Exercise
both invocation forms in release acceptance. This changes tests/handoff only;
the accepted 0.11 wheel must remain byte-identical. No tag existed at the fix.

Current local work is 0.11.0 on feat/offline-load-evidence; 0.10.0 was already
published, so older unpublished notes below are historical. See docs/load.md.
The load protocol kernel is vendored byte-identically with HIL, but both runtimes
remain independent stdlib-only packages. It checks original bindings and record
consistency, not native SCPI replay or HIL's canonical XML reconstruction.

Keep raw-query cache keys command-specific and verify transaction indices against
transcript command starts. Reject huge integers by bounds before float conversion.
Whole-bundle validation precedes all filters, with global verdict/JUnit outside
any truncated Markdown source preview. Unknown cleanup and failed-source partial
measurements never become a passing selected page. Installed inventory is now
21 package files (15 modules, six schemas); cold smoke must use only Trace's
wheel. Joint lab0.10/HIL0.11/Trace0.11 acceptance also covers actual digital and
waveform outputs, including unchanged older producers reverified by lab0.10.

Local 0.9.0 instrument inspect/query/report consumes HIL 0.9.0 self-contained
saved evidence. Keep runtime standard-library-only and file-only. Do not import
HIL/lab packages or launch their executables. See docs/instrument.md.

Pitfalls and boundaries:

- A filtered or empty page must retain the complete original failing verdict,
  JUnit failure/error counts and qualification flags. View processing success
  does not mean a test passed. Invalid evidence never becomes skipped.
- Preserve sample indices/raw byte spans. No verified UTC sample origin exists,
  so instrument evidence uses its own view instead of the host-time timeline.
- Validate embedded bytes and bindings before viewing. Native recomputation and
  HIL's canonical XML check are recorded, not rerun; keep their false current
  verification flags explicit. A signed/authenticated source is not established.
- Use canonical JSON when comparing evidence so bool/int/float differences are
  not lost. Hashing a rewritten bundle does not make inconsistent native/HIL
  status or source bindings valid.
- Markdown excerpts are inert indented ASCII JSON with explicit preview limits.
  Full native evidence stays in the bundle. Do not render untrusted log markup.
- Changes to installed modules/schemas must update the exact package smoke file
  inventory. New schema/fixture files must be staged before sdist construction.
- The release verifier has a separate version-aware exact wheel inventory.
  Instrument 0.9.0 requires both instrument.py and its report schema there too;
  runtime/package-smoke success alone does not qualify a release build.

Each query validates all bundle bytes (up to 8 MiB), regardless of page length.
Base64/JSON parsing and comparison allocate extra memory. Include measured wall
time and Python allocation peaks in acceptance, separate from process RSS and
interpreter startup. No background cache/service is introduced by this view.

## Local 0.10.0 saved waveform views

The separate `waveform inspect/query/report` domain reads self-contained HIL
0.10.0 waveform bundles with recorded lab 0.9.0 verification. There is no lab/HIL
runtime dependency, native voltage conversion, SCPI replay or device execution.
Native recomputation and HIL canonical XML validation remain historical records;
`native_recomputed_now` and `hil_import_checks_reperformed` are false.

- Preserve the whole original failed verdict/JUnit errors under check/channel/
  status filtering, pagination and empty pages. Keep native metrics/raw spans,
  source cleanup/freshness, descriptor context and all false measurement claims.
  Sample times stay outside the host-clock timeline; a hash authenticates no
  execution, physical instrument, DUT, calibration, clipping or bandwidth.
- Read the selected bundle once, at most 20 MiB; validate all embedded bytes,
  ordered explicit source inventory (8 MiB/1,615 native files), hashes and
  verification/summary/metric bindings before filtering. Never open path labels.
  SDS empty RX snapshots are valid; absent files are not. JSON canonical key
  sorting does not define native source inventory order.
- Markdown uses inert indented ASCII JSON with a bounded 8,192-character check
  preview and 1 MiB output cap; retain full evidence in the original artifact.
- New waveform.py and schema must be in both installed smoke's 18-file inventory
  and release verifier's >=0.10 exact inventory. Earlier 0.9 releases retain
  their old inventory and digital artifact compatibility. Use 99.0.0 for an
  unknown-producer negative fixture now that HIL 0.10 is supported.
- Shared test environments may contain old ordinary wheels: explicitly select
  process-only src for source tests, and use fresh wheels/isolated imports for
  installed smoke. Keep Py3.11/3.13 full and changed-path regressions separate
  from the native Replay qualification, which is HIL's responsibility.
- Measure whole-bundle validation even for a passing-only or empty query.
  Base64, JSON and canonical comparisons allocate copies, beyond file limits;
  Python allocation peaks do not establish process RSS or worst-case latency.
- Preserve hash-bound waveform fixture bytes via `-text`; Git normalization may
  otherwise change source archive payloads despite clean status and passing tests.
  Keep one named bundle per scenario; generator reruns must not add duplicate
  `*-bundle.json` copies beside the canonical fixture names.

## Release-preparation digital compatibility correction

Current lab0.9 generates digital reports as well as waveform reports. Keep the
digital path usable with the jointly selected new component versions: verifier
0.8 supports producers0.7/0.8, verifier0.9 supports producers0.7/0.8/0.9. Reject
unknown or impossible version pairs, retain original hashes/verdicts/flags, and
keep `hil_import_checks_reperformed=false`; Trace still does not rebuild XML or
decode signals. Actual lab0.9/HIL fixtures are in examples/instrument-09, including
a genuine native0.9 recheck of a saved producer0.8 report. Installed smoke covers
these five cases in addition to historical digital/waveform views. This fixes a
cross-component release-preflight gap, not a change in decoding semantics.
The initial 140b8eca candidate remains frozen; release preparation must select
the newly validated candidate source and hashes before requesting publication.
