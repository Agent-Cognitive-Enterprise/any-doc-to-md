# Changelog

All notable changes to ADTM will be documented in this file.

The project follows [Semantic Versioning](https://semver.org/).

## Unreleased

_(nothing yet)_

## 0.12.4 — 2026-12-03

### Fixed

- Require glibc as well as Linux x86_64 for the PyMuPDF 1.27.2.3
  native-outline lane; only the `manylinux_2_28_x86_64` wheel was
  compared. A musl x86_64 install now withholds outline evidence.
- Add forged-receipt regression coverage for an unmatched closing fence.

## 0.12.3 — 2026-12-03

### Fixed

- Keep the new 1.27.2.3 native-outline lane on the qualified Linux
  x86_64 platform. The existing 1.27.2.2 gate is unchanged.
- Add forged-receipt regression coverage for unbalanced fences and
  missing conclusion relation operands.

## 0.12.2 — 2026-12-03

### Changed

- Support PyMuPDF 1.27.2.3 for native radical outlines alongside
  1.27.2.2. The Linux x86_64 wheels passed the retained-witness,
  contour and adversarial comparison. See 0.12.3 for the platform gate.

## 0.12.1 — 2026-12-03

### Fixed

- Reject discovery conclusion receipts whose only relation is nested
  inside a fraction or group. The writer and v6 field layout are unchanged.

## 0.12.0 — 2026-12-03

0.11.4 was an unpublished review draft. The discovery receipt is now
`scientific-quality-6`; it retains v5's two proposal boxes and accepts
only a single leading conclusion marker on a relation. Empty and
whitespace-only expression bodies are rejected. Older discovery
contracts are rejected rather than relabelled; ordinary scientific
receipts remain v3.

### Fixed

- Discovery can join touching parenthesized factors when their nearby
  body baselines agree even if the printed fences have different baselines.
- Invalid discovery geometry and full-precision ownership mismatches
  fail diagnostics before receipt quantisation can hide the error.

### Added

- Discovery-only parsing preserves a visible leading therefore sign on a
  supported single-line relation. It does not infer a missing marker.

## 0.11.3 — 2026-12-03

0.11.0, 0.11.1 and 0.11.2 were unpublished review drafts; their changes
are folded in here. Discovery receipts use `scientific-quality-5`; the
unpublished v4 discovery receipts (float glyph bounds) are rejected
rather than reinterpreted. Witness and other scientific receipts remain
`scientific-quality-3`.

### Added

- Experimental `--scientific --no-images --discover-math` proposes native
  PDF formula regions without reference coordinates. It records glyph byte
  ranges, glyph and proposal boxes, associated rules, and either an
  unverified compositional parse or an explicit abstention. References and
  witnessed reconstruction are not accepted in this mode. Staged Markdown
  and publication eligibility do not change.
- Discovery proposal boxes are serialized as integer centipoints
  (0.01 pt), with lower edges floored and upper edges ceiled exactly, so
  each stored box contains its source geometry. Detection and parsing
  keep full-precision coordinates; quantisation happens only when the
  receipt row is written. Receipt validation checks glyph-box containment
  and the proposal box's exact quantisation with integer arithmetic, and
  that referenced rules are eligible horizontal rule records.
- Oversized proposals record the full region and glyph count with an
  explicit `proposal_glyph_limit` abstention, leaving other regions and
  pages available. Page complexity caps still fail diagnostics.
- Tournament results for discovery receipts report unresolved scientific
  fidelity, and discovery is never eligible for promotion.

### Changed

- Discovery makes every page eligible for native outline analysis;
  native geometry records retain glyph font labels for local evidence.
  Neither change adds font metadata to ordinary Markdown.
- The 8 MiB receipt cap and 256-page cap are enforced independently; dense
  discovery runs can reach the byte cap first and then fail explicitly
  with `resource_exceeded`. Measured sizes are in the discovery spec.

## 0.10.1 — 2026-12-02

0.10.0 was an unreleased review draft; its changes are folded in here.
Its unpublished `scientific-chain-reconstruction-1` receipt is replaced
by `scientific-chain-reconstruction-2`.

### Added

- Diagnostic expression sequences join independently witnessed spatial
  operands with owned relations. A bounded aligned continuation and a
  detached parenthesized condition preserve the later Siyavula page-42
  display, including its split not-equals glyph in either extraction
  order. Distinct fraction occurrences remain distinct; no algebraic
  reduction is performed.
- Chain receipts record the relation's equals anchor and claimed glyph
  origins and font sizes. Standalone readback checks continuation
  alignment and each qualifier rule (final relation baseline, detachment,
  shared fence and body baseline) with its own error, and reports reused
  qualifier fences or relation glyphs distinctly. These claims are not
  authenticated by readback; pinned PDF replay verifies that they came
  from the source.
- Polynomial sum starts, including grouped sums, now accept one unary
  plus or minus. Canonical LaTeX attaches the sign without a space, such
  as `$-3$` or `$(-x)$`. This also affects polynomial receipt validation.
- Scientific CLI runs with `ADTM_REQUIRE_NATIVE_OUTLINE=1` refuse an
  unsupported PyMuPDF binding before staging. The retained qualification
  test requires the flag and records the actual binding.

### Changed

- Chain layout thresholds are documented as calibrated on one display,
  not a general detector of qualification or domain restrictions.

## 0.9.1 — 2026-12-02

0.9.0 was an unreleased review draft; its changes are folded in here.

### Added

- Diagnostic native radical reconstruction on the qualified PyMuPDF
  1.27.2.2 bindings. Embedded font identity, glyph ID, page transform,
  contour contact, and paint order are recorded and compared in a
  supervised same-engine replay from the pinned input. This replay is a
  reproducibility check, not independent paint certification.
- Unsupported bindings, unmeasured potentially overlapping glyphs, later
  Type 3 paint, uncomparable font streams and exhausted work budgets
  withhold native radicals. This profile does not render pages, perform
  OCR, or publish Markdown.
- Additive receipt fields: radical trees may carry `outline`; mapped
  glyphs may carry `outline_bbox` and `outline_evidence`.

### Fixed

- Retained page-40 radical sign boxes are remeasured from Poppler output,
  separately from the ADTM parser; the previous boxes did not contain
  the measured sign contours.

### Changed

- The radical parser allows up to 0.04 em (was 0.02 em) of join-side
  metric overlap between the sign and its operand. The value is
  calibrated on four retained signs and is not validated on other fonts.
- Native outline tests skip with an explicit reason on PyMuPDF versions
  other than 1.27.2.2; set `ADTM_REQUIRE_NATIVE_OUTLINE=1` to make them
  fail. The runtime withholds native radicals on those versions.

## 0.8.0 — 2026-12-01

### Added

- Diagnostic radical witnesses add literal glyph mapping and supervised
  replay. Native PDF radical structure and LaTeX are always withheld:
  this release does not obtain trusted sign outlines.
- Experimental, model-only: the spatial parser, receipt readback and the
  `scientific-radical-reconstruction-1` contract can compose radicals
  from supplied `outline_bbox` evidence. No runtime component produces
  that evidence, so no CLI run can emit a radical reconstruction. A
  forged receipt claiming one passes strict schema validation but is
  refused by supervised replay during isolated conversion.

### Changed

- Corrections within the unreleased 0.8.0 draft: sign contact is never
  inferred from padded paint bounds, and the draft's radical paint-join
  visibility exception is removed. Detached rules in native PDFs cannot
  qualify based on overlapping paint boxes.

### Fixed

- Composite fraction coverage uses path extents, matching receipt
  readback; split and overlap checks still use stroke padding.
- Enclosing, earlier rectangular panel fills are ignored by both
  spatial parsers. Radical readback binds indexed glyph geometry and
  uses `glyph_ranges` rather than overloading the fractional block map;
  literal comparison does not insert separators between glyph ranges.

## 0.7.0 — 2026-12-01

### Added

- Independently annotated stacked fractions can now be reconstructed in
  scientific receipts. A bounded tree records the source bar, numerator,
  denominator, and owned glyphs, including supported nested fractions.
  Original diagnostic Markdown and publication eligibility are unchanged.

### Fixed

- Fraction readback binds operand bounds to indexed glyphs and checks
  the isolated worker's interpretation against the parent-pinned source
  annotation. White or transparent paint and mixed fill/stroke rules
  cannot qualify as bars.
- Fraction structure is verified with or without `--reconstruct-math`,
  which controls receipt emission only.
- The isolated CLI replays claimed fraction passes from pinned inputs
  under the worker budgets. Verification-only annotations leave ordinary
  risk regions unchanged, and pin failures report their cause.
- Every fraction witness row is replayed before publication, so staged
  status-only or literal-only PASS claims and disguised failures are
  refused. Runs with a fraction annotation always pay one replay.
  The replay comparison is type-exact and covers the whole receipt
  except wall-clock `elapsed_ms`: every witness row, page, risk region,
  option, version and provenance field.
- Scientific quality receipts accept only `PASS`, `FAIL` or `NOT VERIFIED`
  as row verdicts. Document-level verdicts must equal the diagnostic-only
  values, and `scientific_fidelity` must match the row failures.
  Statistics counts must be non-negative integers and `elapsed_ms` a
  non-negative number representable as a finite float64.

## 0.6.0 — 2026-12-01

### Added

- The scientific diagnostic profile can verify a bounded polynomial witness
  from spatial glyph ownership and independently annotated operands. It records
  LaTeX and exponent-owner pairs in its receipt, never in published Markdown.
  One mapped PDF block may span multiple extracted lines when its visible
  glyphs compose a single expression; cross-block assembly is not supported.

### Fixed

- Scientific paint analysis no longer treats a shared paint operation's
  bounding box as the ink of a one-glyph font trace within that operation.

## 0.5.4 — 2026-11-30

### Fixed

- Paragraph repair now fingerprints `index.md` from its raw bytes and
  writes its artifacts with `newline=""`. Previously the recorded
  hashes came from newline-normalised text, so on Windows (CRLF) no
  repair candidate was ever trusted and repair never published. On
  every OS, a CRLF `index.md` replaced by different LF content could
  also be trusted wrongly. Old sidecars made from CRLF input are now
  correctly untrusted; the next run rewrites them. Fix extensions now
  restore `index.md` byte-for-byte after running; a text-mode rewrite
  changed its line endings.
- The HTML converter resolves `file:` image URLs with `url2pathname`,
  so local images under `file:///C:/...` are copied on Windows instead
  of skipped as "outside HTML directory". A `file://<host>/...` URL
  naming another machine, or `file:////server/share/...` (a UNC/SMB
  path on Windows), is now skipped with a warning, even with
  `allow_file_outside_html_dir`. Before, the first resolved against
  the current directory and the second could read over SMB.
- `run_subprocess` tests use the running interpreter instead of POSIX
  `echo`/`false`/`sleep`, so they run on Windows. The non-zero-exit
  case now asserts the exact code; before, a missing `false` (-1)
  passed it. Test-only.

## 0.5.3 — 2026-11-30

### Fixed

- `test_localized_corruption_cannot_hide_in_a_long_clean_document`
  writes and reads its fixture as UTF-8 explicitly, so it no longer
  fails under a cp1252 Windows locale without Python UTF-8 mode.
  `test_release_version_and_changelog_are_consistent` reads
  `pyproject.toml` and `CHANGELOG.md` as UTF-8 for the same reason.
  The suite now passes under a non-UTF-8 C locale. Test-only; no
  runtime behavior changed.

## 0.5.2 — 2026-11-30

### Fixed

- Strict sidecars detect encoded PNG, JPEG, GIF, TIFF, PDF, WebP, BMP
  and SVG payloads at any base64 alignment, so a short prefix, an extra
  trailing character or a mismatched length no longer hides them.
  Payloads split by one to three `=` or whitespace characters (including
  MIME line wrapping and CRLF folding) are rejoined and scanned. An
  RFC 2397 `data:` URI whose unbroken header (at most 256 characters,
  parameters such as `;charset=utf-8` included) ends in `;base64,` is
  refused; prose such as `data: below; base64, ...` is not. Long ordinary
  URLs and paths remain accepted. Hex, base32/ascii85 and payloads split
  by other characters or by four or more separators are still not
  detected. The guard lives in `anydoc2md.output_qa.strict_media`.

## 0.5.1 — 2026-11-30

### Fixed

- Strict PDF receipts preserve ordinary long URLs and paths while
  rejecting recognized encoded media. The scientific worker no longer
  inherits the document directory as a Python import root.
- Scientific quality v3 labels staged Markdown and receipt-only math
  explicitly, rejects inconsistent reconstruction records, and does
  not publish a diagnostic receipt for rejected staged output.
- Known raster placement no longer withholds disjoint visible text.

## 0.5.0 — 2026-11-30

### Added

- Source-pinned scientific structural witnesses and opt-in
  `--reconstruct-math` for verified diagnostic expressions only.
- Scientific paint dispositions, executable source fingerprints, and
  supervised scientific PDF workers with explicit resource limits.

### Fixed

- Isolate strict automatic-audit scratch files and validate the exact
  returned and published artifact inventories, including strict JSON receipts.

## 0.4.1 — 2026-11-30

### Fixed

- Report omitted PDF stencil masks and unresolved shadings without
  extracting image bytes. Detect thin filled rules in fraction and grid
  candidates without treating them as reconstructed mathematics.
- Report filled vector paths (bars, arrows, filled diagrams) as
  unresolved scientific regions, as stroked paths already were, and flag
  spaced ASCII `+`/`-` operators, unspaced `+` and signed digits as
  equation candidates.
- Reject active media in strict output and atomically refuse a
  destination created during publication, even when it is empty.
- Reject incompatible opt-in settings before conversion. Report
  diagnostic completion separately from winner qualification and mark
  tables as unassessed when the strict classifier skips its table scan.

## 0.4.0 — 2026-11-29

### Added

- Native PDF strict image exclusion via `--no-images` and typed
  `ExtractionOptions`. Unsupported adapters return incompatibility;
  existing CLI output destinations are refused without deleting files.
- Opt-in deterministic scientific diagnostics with page-local raw glyph and
  drawing evidence, reference checks and a versioned quality receipt.
  Diagnostic candidates are not eligible for automatic scientific use.

## 0.3.1 — 2026-11-29

### Changed

- Include the scientific extraction investigation, reproduction guide and
  proposed remediation plan. This documentation update does not change
  conversion behavior or add a strict image exclusion option.

## 0.3.0 — 2026-11-18

### Added

- Write `removed-blocks.json` with original text, page, bounds and reasons for
  text filtered by an explicit length override, decorative punctuation or
  audited repeated edge furniture.
- Write `skipped-images.json` with page/xref/reason diagnostics for isolated PDF
  image extraction or transcoding failures.
- Flag replacement characters and unexpected controls with line numbers and
  code points in output QA. Warnings preserve text and require source review;
  they do not silently repair content or assert it is publishable.

### Changed

- Lower the default PDF `min_text_len` from 10 to 1 to preserve nonempty
  labels, headings, units and quantities. Explicit overrides remain supported.

### Fixed

- Preserve larger Part headings above numbered Chapters and reserve smaller
  subsection levels when promoting numbered families, avoiding level collisions.
- Keep a promoted numbered family nested below a recurring intermediate parent
  (for example Part > Chapter > "Exercise N:") instead of lifting it to the
  parent's level. A larger size qualifies only when at least two of its headings
  each introduce family members, so one-off covers and diagram letters do not.
- Bound promoted numbered families at equally prominent non-family headings,
  including Skills and Glossary, and bind promotions to block identity rather
  than identical smaller TOC text. Uniform running-only labels are not retained
  merely because the extractor classified them as headings.
- Convert PDF-native image codecs, including JPEG 2000, to browser-renderable
  PNG before hashing and publishing image assets.
- Remove exact repeated margin/navigation text and sequential page numbers
  across at least `running_header_min_pages` pages (minimum three), grouped by
  stable edge position. Only separator-delimited leading/trailing page numbers
  vary; changing Step N headings, embedded digits and units stay distinct.
  Record each removal for source inspection rather than claiming perfect
  furniture classification.
- Preserve the first strongest real heading when removing its running copies,
  including headings that share a margin band with smaller repeated labels.
- Keep larger numbered title families as peer sections above smaller headings;
  covers and figure labels no longer consume all heading ranks. Narrative
  figure/table references are not emitted as section headings.

## 0.1.3 — 2026-06-10

### Added

- **Deterministic paragraph-continuity repair** for row-sliced Markdown prose.
  Default conversions now run a local, quality-gated repair before
  project-local fix extensions. Accepted repairs preserve raw adapter
  `index.md`, publish through `index_fixed.md`, and write bounded repair
  evidence sidecars in staging.

- **Repair opt-out** via `--paragraph-repair off` in the CLI and
  `paragraph_repair="off"` for `run_full_tournament(...)`. Existing CLI and
  module calls remain compatible.

- **Row-sliced paragraph QA visibility** through the warning-level
  `paragraph_not_row_sliced` check and modest score penalty, so unrepaired
  fragmented prose is less likely to win without becoming a hard gate.

- **Structured QA issue metadata** on built-in warning/failure results:
  optional `violation_type`, `severity`, and `confidence` fields are emitted for
  consumers that need issue classification. Legacy pass-shaped check payloads
  and extension results without explicit metadata remain unchanged.

- `anydoc2md-result.json` now includes top-level `adapter_results` with full
  per-adapter run status, timing, exit code, and error-message evidence.

### Changed

- Fix extensions now build on a trusted paragraph-repair candidate when one is
  present, while keeping the raw adapter output available for inspection.

- Selection, publishing, and post-selection audit consistently evaluate the
  effective candidate Markdown (`index_fixed.md` when present).

- The public benchmark corpus includes a row-sliced text fixture that proves the
  default repair path through the real CLI/in-house/tournament pipeline.

### Fixed

- Stale generated staging artifacts are cleared more aggressively before reruns
  and after failed adapter runs, preventing prior outputs from being selected or
  published accidentally.

- Paragraph-repair and staging cleanup now handle files, directories, symlinks,
  broken symlinks, and concurrent cleanup races safely.

- Tournament wall-clock timeout handling now returns a timeout result without
  waiting for a blocked adapter thread to finish. Python cannot kill a running
  thread, so full late-write isolation still requires a process-level adapter
  boundary.

- Direct selector calls now honor a runner-written `adapter_result.json` sidecar:
  if it records a non-`ok` status, that adapter is disqualified before any
  Markdown is scored, even if a late `index.md` exists on disk.

## 0.1.1 — 2026-04-29

### Fixed

- **TXT converter list/line preservation** — plain-text bullet lists (`- `,
  `* `, `+ `, `•`), numbered lists (`1. `, `2. `…), and field-style lines
  (`Key: Value`) are now preserved on separate lines in the generated Markdown.
  Previously all internal newlines within a blank-line-separated block were
  collapsed to a single line, destroying list structure.
  (`src/anydoc2md/format_converters/txt_converter.py`)

- **Fix-extension score guard** — the incremental fix loop now compares each
  candidate fix against the *current best score* rather than the original
  baseline, preventing a worse later fix from replacing a better earlier one.
  (`src/anydoc2md/fix_application.py`)

### Changed

- Fix extensions are now applied to **every adapter's output**, not only the
  inhouse adapter, giving all adapters an equal chance to benefit from
  project-local post-processing hooks.

- Adapter execution is **parallel by default** (`ThreadPoolExecutor`); a
  wall-clock timeout guard (`timeout_s + 15 s`) produces a `timeout` error
  result for hung adapters so the tournament always completes.

- Per-adapter timing table is printed to the CLI after conversion showing name,
  QA score, wall-clock time, and `[winner]` marker.

- CLI flags renamed for clarity: `--project-qa` → `--qa`,
  `--project-inhouse` → `--fix`, `--project-qa-all` → `--qa-all`,
  `--project-inhouse-all` → `--fix-all`. Project extension directories renamed
  `inhouse-extensions/` → `fix-extensions/`.

- `winner/` promotion now prefers `index_fixed.md` (post-fix output) over
  `index.md` when a fix extension improved the QA score.

### Added

- `src/anydoc2md/fix_application.py` — standalone per-adapter incremental fix
  loop with score-guard and `index_fixed.md` write/cleanup logic.
- `src/anydoc2md/scaffold_staging.py` — scaffold staging logic extracted from
  `cli.py`.
- `tests/test_txt_converter.py` — 12 tests covering list preservation,
  field-style line preservation, and prose collapse.
- `tests/test_fix_application.py` — 14 tests covering the score-guarded fix
  loop including the regression for the running-best comparison.

## 0.1.0 — 2026-04-23

- Initial public release. Document-to-Markdown conversion, QA checks, adapter
  tournaments, LLM-assisted audit helpers, and benchmark tooling under
  Apache-2.0. Inhouse adapter handles PDF, HTML, and TXT natively; LibreOffice
  adapter handles DOC/DOCX/ODP/ODS/ODT.
