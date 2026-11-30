# HANDOFF

## Current objective
Independent review of the approved scientific extraction Slices 1–3.
The code is in PRAI's ADTM submodule at main baseline `9b7ec02e`,
with uncommitted changes for version 0.4.1, including the follow-up
for all ten review findings and the Slice B residuals.

## Completed in this session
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
STOP for independent adversarial review. Challenge the image capability
boundary, source-to-output mappings and scientific/no-winner gates.
After owner approval, qualify narrow source-supported raised powers
and composite operator reconstruction. No holds are lifted by this run.

## Important files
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
2026-11-30 01:01 UTC
