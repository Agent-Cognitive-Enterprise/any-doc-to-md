# HANDOFF

## Current objective
Owner decision on the v5 proposal box form, then review and commit of
ADTM 0.11.3 native discovery in PRAI's submodule at `1517c95`. No
scientific release or Ludus delivery.

## Completed in this session
- December 3 Slice 2: v5 discovery receipts with exact outward
  integer-centipoint boxes; measured size, time and RSS; SABRE nits fixed.
- December 3 Slice 1: corrected the v4 diagnostic veto, tested the
  independent receipt byte cap and rule bounds, and removed cubic ordering.
- December 2 Slice J: qualifier regression, local oversize abstention,
  nested rule ordering, and v4 checks for discovery receipts. Added
  generated-PDF and readback negative controls.
- December 2 Slice H: folded unreleased 0.10.0 notes into 0.10.1;
  distinct errors for reused fences/relation glyphs and each qualifier
  rule, all attacks pinned by message. A trial 0.25 em origin bound was
  removed after SABRE showed it rejects legitimate receipts. SABRE APPROVE.
- December 2 Slice G: accept both split not-equals orders and validate
  continuation and qualifier claims in standalone v2 receipt readback.
  Added generated-PDF controls and reran matched benchmarks.
- December 2 Slice F: placed existing spatial operands in a bounded
  relation sequence, with owned split not-equals, continuation and
  qualifier. The seven-witness CLI gate records the qualified binding.
  Candidate discovery ran separately with no witness input.
- December 2 Slice E: Type 3 fill/stroke/candidate gates isolated by
  tests; binding drift skips by default and fails with
  `ADTM_REQUIRE_NATIVE_OUTLINE=1`; 0.04 em documented as calibrated;
  CHANGELOG consolidated into 0.9.1. Two SABRE rounds (APPROVE WITH
  RESIDUALS); all residuals addressed.
- December 2 Slice D: remeasured all four retained sign boxes with
  Poppler, documented and tested the operand overlap boundary, and
  made unsupported bindings fail qualification. Added fail-closed
  native paint and work-limit controls.
- December 2 Slice C: extracted bounded embedded-font outlines from the
  actual native text-paint device, bound a unique contour-to-vinculum
  join, and ran same-engine comparison. Original sign box adjustments
  were challenged; preserved as historical evidence only.
- December 2 Slice B: outline model labelled experimental; native
  detached-rule test isolates the outline gate (979 passed); overpaint
  barrier documented. SABRE APPROVE WITH RESIDUALS, all addressed.
- December 2 Slice A: detach parser contact from padded paint boxes.
  Native PDF radicals are literal-only without trusted sign outlines.
- Slice 8: align parser/readback radical constraints and preserve
  fraction and polynomial gates. Its isolated-paint-bound positive is
  superseded: the padded box accepted a detached rule (Dec 2 Slice A).
- Slice 6: every fraction row is replayed and the whole receipt (minus
  `elapsed_ms`) must match type-exactly; strict schema closes verdicts
  and statistics. SABRE rounds 1-7, final APPROVE.
- Slice 5: separately supervised PDF replay rejects staged fraction
  PASS claims that cannot be reproduced; pin failures name the cause.
  Verification-only fraction evidence no longer changes page risk regions.
- Slice 4: bind fraction receipt geometry to glyph indices and check
  the isolated worker against a parent-pinned annotation. Refuse
  white, transparent and mixed paint. Structure verification no
  longer depends on reconstruction emission.
- Slice 3: verify the first standalone physical-page-42 fraction by
  unique glyph and painted-bar ownership, including synthetic nested
  fraction controls. The combined CLI run preserves the page 41 gate.
- Review follow-up: a generated PDF now exercises CLI polynomial
  reconstruction in the default suite, with an identical-literal
  baseline-digit negative control. Documented the one-block,
  multiple-extracted-line allowance.
- Page 41: corrected shared-paint glyph bounds, proved the clean paint
  prefix, composed a bounded polynomial from glyph geometry, and matched
  it against independently annotated source relationships. Receipt only.
- Slice H (0.5.4):
  - Paragraph-repair fingerprints use raw bytes, writes use
    `newline=""`, and fix extensions restore `index.md` byte-for-byte.
  - HTML `file:` URLs go through `url2pathname`; remote-host and UNC
    URLs are refused.
  - The `run_subprocess` tests are portable.
  - SABRE APPROVE.
- Slice F: `test_text_integrity_qa` and `test_pdf_preservation` read
  and write as UTF-8 explicitly. The suite passes under a non-UTF-8 C
  locale. PRAI `sync-code` now ships `examples/benchmark-corpus/`.
  SABRE APPROVE.
- Slice E: the strict-sidecar media guard (now in
  `output_qa/strict_media.py`) finds payloads at any base64 alignment,
  rejoins splits of 1-3 `=` or whitespace characters, and refuses
  unbroken RFC 2397 base64 data URIs. Long URLs and paths stay accepted.
  SABRE rounds 1-3 went from REQUEST CHANGES to APPROVE.
- Slice D: preserved ordinary long URL/error text, isolated worker
  imports, and validated quality-v3 staged receipt and reconstruction
  ownership. Disjoint raster paint no longer withholds unrelated text.
- Slice C: strict audit isolation and final gating; conservative paint
  and byte-range validation; bounded scientific workers; executable
  source fingerprints; narrow independently witnessed diagnostic
  expressions. No training eligibility or qualified publication.
- Slice B: filled-only vector paths now produce `NOT VERIFIED`
  regions; ASCII `+`/`-` operators and signed digits are equation
  candidates. SABRE: APPROVE WITH NITS, nits addressed. Local 720 passed.
- Follow-up: stencil masks and shadings, filled rules, real PDF
  witness controls, native no-replace rename, active-media refusals,
  and explicit CLI, version and table-metadata behavior.
- Added typed strict image exclusion for native PDF. CLI and public
  tournament API refuse unsupported adapters before invocation. Image
  QA does not extract images when omission is intentional. Existing
  strict output destinations are refused, not cleared.
- Captured page-local PDF glyph and vector evidence and protected
  diagnostic blocks from prose repair. Source-bound regional comparisons
  and unresolved coverage both prevent false qualification.
- Verified both historical seals. Replayed the cover and eight-page
  development subset. Default Markdown and assets match the approved
  baseline; strict runs exported no images. No scientific output was
  published. Actual p41/p42 reference checks found two mismatches and
  one unsafe mapping.

## Current status
ADTM 0.11.3 draft: 1,124 passed with all seven retained witnesses
(PyMuPDF 1.27.2.2). PRAI backend: 6,124 passed, 46 skipped, 13 xfailed.
Discovery receipts are `scientific-quality-5` with integer centipoint
boxes; the 256-page copy of the sample now fits (6.4 MB), a synthetic
dense page does not (about 115 pages fit). In-sample scores unchanged
(25/35 localized, 17/35 exact; one annotator, tuned once). No managed
sync without rollout approval. Evidence: `docs/progress/20261203.md`, Slice 2.

ADTM 0.10.1 draft: both split orders, a lower continuation, and a
detached condition are covered without the retained PDF. Readback does
not authenticate claimed layout; pinned CLI replay does. Fixed
thresholds are calibrated to one display. ADTM 1,037 passed; PRAI
backend 6,124 passed, 46 skipped, 13 xfailed. See December 2 Slice H
and `/home/user/prai-research-archive/adtm-chain-residuals-20261202-rR1YxsBA/REPRODUCE.md`.

Historical ADTM 0.10.0: the six existing witnesses and the page-42 chain
pass in one diagnostic CLI run on PyMuPDF 1.27.2.2. The chain retains
the printed domain restriction and does not algebraically simplify.
Unsupported cancellation marks withhold structure and keep raw paint
regions. ADTM 1,023 passed; full local PRAI backend 6,124 passed,
46 skipped, 13 xfailed. Reproduction: `/home/user/prai-research-archive/adtm-chain-20261202-A0GmrYyP/REPRODUCE.md`.
See December 2 Slice F for the evidence seal and discovery results.

Historical ADTM 0.9.1: six retained witnesses pass with Poppler-derived
sign boxes and same-engine supervised replay on PyMuPDF 1.27.2.2.
This is neither human annotation nor independent contour verification
by the receipt reader. Unsupported paint or bindings withhold native
radical structure. No raster profile, OCR, qualified Markdown or
consumer delivery. ADTM default: 1,009 passed, 3 skipped; qualification
(retained PDF + `ADTM_REQUIRE_NATIVE_OUTLINE=1`): 1,012 passed. PRAI
backend (Slice D): 6,124 passed, 46 skipped, 13 xfailed. PyMuPDF is not
pinned (owner decision); confirm 1.27.2.2 per host before relying on it.
PRAI's `prai_remote test <host> adtm` does not set the variable.
Reproduction: `/home/user/prai-research-archive/adtm-outline-review-20261202-Mvc9ggx8/REPRODUCE.md`. See December 2 Slice D.
Managed Linux/macOS/Windows not tested because the unreviewed package
cannot be deployed under the owner's current sync freeze.

ADTM 0.7.0 draft: 956 local tests passed with both real development
witnesses opted in. Page 42 emits `\frac{x^{2} + 3x}{x + 3}` in its
diagnostic receipt only; the LaTeX is not in Markdown. At that point
the later chain and whole-document fidelity were unverified.
Evidence: `/home/user/prai-research-archive/adtm-page42-20261201-eACJgwmh`. See `docs/progress/20261201.md`.
Slice 6 residuals evidence: `/home/user/prai-research-archive/adtm-fraction-residuals-20261201-yrKP1GEi/REPRODUCE.md`.
Replay follow-up: `/home/user/prai-research-archive/adtm-fraction-replay-20261201-PyylVeUI/REPRODUCE.md`.
Full PRAI backend: 6,124 passed, 46 skipped, 13 xfailed. This revision
is unverified on managed macOS/Windows; no live sync.
Slice F (0.5.3): 835 passed locally and on managed Linux and macOS.
Windows, default locale: 818 passed, 17 failed, with the same IDs as the
archived baseline. The earlier environmental failures are resolved.

Slice E (0.5.2): 835 package tests pass locally. The full PRAI backend
on the final code passed on all four hosts (5954/37/13, 5944/47/13,
5942/49/13, 5819/172/13). Managed package runs have only environmental
failures: `sync-code` drops `examples/benchmark-corpus/` (3 tests on
every host), and Windows without UTF-8 mode fails
`test_text_integrity_qa`. Otherwise Windows matches its 17-failure
baseline. See the Nov 30 progress and spec Slice E section.

Slice D ADTM: 789 passed locally, Linux and macOS. Windows 772 passed
with the same 17 baseline failures. Full backend on the exact final
source passed on all four hosts; see Nov 30 progress. The installed
wheel preserves default output and withholds scientific candidates.
Verified local 106-file evidence seal `0650b1e416bb43c432075335c3d6a05ed5fbbe7c07a69502908b42a1bf9c84a7`.

Slice C: 777 passed local/Linux/macOS package tests; Windows 760 passed
with the same 17 failure IDs and substantive signatures as the approved
baseline. See [Slice C qualification](docs/specs/scientific-adversarial-remediation.md)
for measurement and gate limits. The two historical delivered file pins
were independently rehashed; historical worker source is still unknown.
Final PRAI integration passed 15 tests on each host, including local.
Verified local Slice C seal (766 entries): `3563496f32162a4894e9df170c1851c9965c533b5c33f37a896c0b3ed67334fe`.

Slice B: local 720 passed; remote ADTM package suites not re-run (no
managed preset); win-box sync failed, see PRAI progress 20261130.
Local ADTM: 709 passed. Paired managed package runs: Linux and macOS
709 passed; Windows 692 passed and the same 17 failures as the 665-test
baseline (648 passed there). Offline wheel build/install and strict cover
smoke passed. The current scorecard distinguishes diagnostic gates from
unverified reconstruction, full scientific coverage, and release
readiness. See the [qualification report](docs/specs/scientific-remediation-slices-1-3.md)
and [progress](docs/progress/20261130.md) for the evidence.
The original 0.4.0 local 154-file seal remains unchanged:
`758ee316ecb25520d3800769f8e94824d3e9cb4139c3df970973f7c8368a7942`.
The 0.4.1 follow-up's 107-file local seal is `d8847acbd7a57c903bf98b7289cbadaee574df03bdd59578fa9c0177f282f49e`.
No independent off-host backup verified.

## Next step
Owner decides whether v5 proposal rows keep float `bbox` beside
`box_cpt` (current) or drop it; then reviews and commits ADTM 0.11.3 and
updates PRAI's gitlink. Page-level receipt partitioning is a separate
investigation. Qualification runs need `ADTM_REQUIRE_NATIVE_OUTLINE=1`.

## Important files
- src/anydoc2md/output_qa/scientific_fixed_point.py
- docs/specs/scientific-math-discovery.md
- src/anydoc2md/output_qa/scientific_discovery.py
- tests/test_scientific_discovery.py
- src/anydoc2md/output_qa/scientific_chain.py
- src/anydoc2md/output_qa/scientific_chain_layout.py
- src/anydoc2md/output_qa/scientific_chain_evidence.py
- src/anydoc2md/output_qa/scientific_spatial_receipt.py
- tests/test_scientific_chain.py
- tests/test_scientific_chain_condition.py
- tests/fixtures/siyavula-page-42-chain.json
- src/anydoc2md/format_converters/_pdf_glyph_outlines.py
- src/anydoc2md/format_converters/_pdf_outline_fonts.py
- tests/test_scientific_native_outline.py
- src/anydoc2md/output_qa/scientific_radical.py
- tests/test_scientific_radical.py
- docs/specs/scientific-recognizer-interface.md
- src/anydoc2md/output_qa/scientific_fraction.py
- src/anydoc2md/output_qa/scientific_fraction_evidence.py
- tests/fixtures/siyavula-page-42-fraction.json
- tests/test_scientific_fraction.py
- tests/test_scientific_fraction_replay.py
- src/anydoc2md/output_qa/strict_media.py
- tests/test_strict_encoded_media.py
- docs/specs/scientific-adversarial-remediation.md
- docs/specs/scientific-remediation-slices-1-3.md
- docs/specs/scientific-extraction-reproduction.md
- docs/progress/20261130.md
- src/anydoc2md/extraction.py
- src/anydoc2md/format_converters/_pdf_scientific_geometry.py
- src/anydoc2md/output_qa/scientific_reference.py
- tests/test_strict_extraction.py
- tests/test_scientific_profile.py

## Notes for next session
Retained source bytes and diagnostics remain outside Git. No new binary
fixture is intended for tracking. The standalone dirty table branch at
`903898c` is separate and untouched. Holdout, TRACE, DEV, MinIO sources
and consumer delivery were not changed. No commit, merge, push or
publication. Before updating PRAI's gitlink, the new ADTM commit must
be made available by the owner.

## Last updated
2026-12-03 05:36 UTC
