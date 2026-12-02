# Scientific remediation: Slices 1–3

Historical implementation and self-assessment. Independent review of
`293e510d` returned REQUEST CHANGES (11 PASS, 4 FAIL, 3 NOT VERIFIED).
The [Slice C qualification](scientific-adversarial-remediation.md)
records current behavior and does not replace that independent disposition.

## Identity and boundaries

PRAI's ADTM submodule, main baseline `9b7ec02ee587f8209ad1ab479004bdcb424d196e`,
working draft `0.4.1` after review of the `0.4.0` draft. The historical
worker reported `e35c3b2`, with an
unverified dirty tree and no delivered bytes available to this reviewer.
Investigation main was `56621d51e7f0f35f16f3a745f49a66969633b830`.
The standalone dirty table branch remains at `903898c37d94ab4a3224dade80b50252208c9b58`;
its patch, outputs and table inference were not used in the implementation.
Existing seals were verified. No holdout, source writes, consumer delivery
or production operation was performed.

## Runtime contract

- **Strict image policy:** `ExtractionOptions(image_policy="omit_strict")`
  (CLI `--no-images`). Initial capability: in-house 1.0 PDF only; other
  adapter inputs return `incompatible` without backend invocation. The
  normal audit setting remains independent. To prevent plugin bypasses,
  neither opt-in profile runs project-local extensions or prose repair.
  A source path by itself does not enable strict mode.
- **Image QA:** counts from raster paint metadata describe placements,
  not unique figure bytes or fidelity. Image-dependent QA is
  `not_applicable`. The strict classifier skips legacy table scans;
  `traits.table_count` and `traits.is_table_heavy` are null, and audit
  text says tables were not assessed.
  CommonMark and HTML parsing discriminate active
  image markup from literal examples in code or escaped text. Active
  images, image-file links, media elements, image controls, style
  attributes and unexpected files are
  refused; plain path discussion is not. This is not a browser sandbox or
  a claim about all renderer dialects. Ambiguous active source-authored
  markup is refused, not silently rewritten. `strict-image-omissions-2`
  records raster placements (including stencil masks) and separately
  reports unresolved PDF shadings in `omitted-visuals.json`; vector dependencies may only be apparent in
  scientific geometry. Captions remain ordinary source text.
- **Publication:** CLI opt-in output paths must not exist, even if empty
  or previously ADTM-owned. Use a different destination for a retry.
  Each job has a fresh staging child; stale or late adapter writes do not
  become selectable. Only known files are promoted, and the final tree is
  checked before an atomic no-replace directory rename. Linux uses
  `renameat2(RENAME_NOREPLACE)`, macOS uses `renamex_np(RENAME_EXCL)`,
  and Windows uses non-replacing `os.rename`. An unsupported platform or
  filesystem fails closed. Tests cover interruptions and a destination
  created after preflight, not the storage stack. Power-loss durability
  and hostile mutation by another user with filesystem write access are
  outside scope. Without explicit staging the CLI removes its temporary
  job; an explicit staging path retains owned candidates for review.
- **Deterministic science:** `ExtractionOptions("omit_strict", "scientific")`
  (CLI `--no-images --scientific --audit-mode light`). Science requires
  strict image exclusion, defaults to light audit and rejects explicit
  auto audit. Both opt-in modes reject project-directory and extension
  settings and explicit auto repair. Science disables callbacks, including implicit
  scaffolds. Full-fidelity scientific diagnostics and non-PDF scientific
  adapters are not qualified. No training-eligible output exists at this
  milestone; a matching regional check cannot establish full coverage.
  CLI exit 1 means no qualified winner. `diagnostic_completed: true`
  indicates successful diagnostic execution, not eligibility. Exit 2
  means a usage or publication error.

## Geometry, reference and eligibility

`scientific-pdf-geometry-1` yields one physical input page at a time.
The SHA-256 identifies the bytes read, and nested array positions
`(page, block, line, span, character)` identify glyphs in extraction order.
Raw PyMuPDF records retain font, size, origin, bounding box, writing mode
and direction, alongside ordered vector strokes and raster paint locations.
These describe source extraction, not established reading order or
attachment. Diagnostic Markdown encloses blocks in fences to prevent
ordinary reflow or accidental interpretation. Ranges are half-open
UTF-8 byte ranges, pointing to protected block text, not to fences.
The five selected full geometry pages are external evidence only.
Thin filled rectangles and near-axis stroked segments can be candidate
rules; they do not establish numerator, denominator or cell semantics.
Every painted path, filled or stroked, also gets its own `NOT VERIFIED`
region, so filled bars, arrows and diagrams are never silently dropped.
Grid candidates are reported in addition to their rule paths. The region
list is unbounded: page-covering background fills, invisible paths and
drawing-heavy pages all add regions (a synthetic 20,000-rectangle page
produced a 4.7 MB receipt). Region counts are evidence volume, not
defects, and receipts stay `diagnostic_only`.
Equation candidates include ASCII `+`/`-` between spaced operands,
unspaced `+` between word characters, and signed digits such as `-6`,
`-.5` or `10^-6`. Hyphenated words, ISO dates and identifiers such as
`COVID-19` are not flagged. Spaced ranges and dashes (`10 - 12`,
`Smith - Jones`) are flagged; unspaced subtraction (`2x-3y`), en dashes
and `^`/`*` notation are not.

`scientific-math-latex-1` reserves inline `$...$` and display
`$$...$$` in later qualified output. Escape a literal dollar with
`\$`; raw diagnostic fences are literal, and no math delimiters are
injected now. Source/output byte mapping stays outside Markdown.
Neither position nor proximity authorises reconstruction.

An independent `scientific-source-reference-1` JSON has
`source_sha256`, integer `annotation_version: 1`, and distinct
`witnesses`. Each witness requires `id`, 1-based physical input
`page`, rectangle `bbox` (x0, y0, x1, y1 in PDF points),
`evidence_type` (`rendered_source` or `authored_structure`),
`annotation`, `interpretation`, `expected`, `qualifiers` and
`relationships`. Source-bound mappings refuse clipped or unlocated
regions. Optional `representation` defaults to `literal`; setting it
to `scientific-math-latex-1` makes the reader check math delimiters in
the expected fragment. Exact UTF-8 comparison checks the annotated representation,
including sign, operator, grouping and line structure. Qualifiers and
relationships are reviewer context, not a runtime AST. The input
reference digest is bound; its annotation authorship is not authenticated
by this format. Absence of a reference or a safe mapping is NOT VERIFIED.

`scientific-quality-1` binds the source and candidate digests,
adapter/package/engine versions, options, optional reference digest,
coordinates, output ranges, processing statistics and eligibility.
Package version comes from installed distribution metadata (null if
unavailable). Install the tree being qualified; a source override
can otherwise shadow the installed distribution.
Conversion success, structural qualification (not certified by this
receipt), positive regional comparison, mismatch and unresolved fidelity
are distinct. The selector disqualifies scientific corruption and
unverified coverage before scoring. It emits no qualified winner and
does not publish diagnostic Markdown as `index.md`. No partial
consumer eligibility, table synthesis or scientific repair is authorised.

## Reproduce

Run from `packages/any-doc-to-md`; use the installed ADTM test environment
with PyMuPDF 1.27.2.3 and markdown-it-py 4.2.0 (the package supports
markdown-it-py 3.x–4.x). For approved baseline comparison, use
`git archive 9b7ec02ee587f8209ad1ab479004bdcb424d196e` into a new
directory and substitute that directory's `src` for the default command.
The benchmark utility itself stays identical for both trees.

```bash
export PYTHONPATH="$PWD/src" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
archive="$HOME/prai-research-archive/adtm-scientific-investigation-20261129"
out=$(mktemp -d)
python -m pytest -q
unshare -Urn python scripts/replay_siyavula_witnesses.py \
  "$archive/siyavula-retained.pdf" "$archive/siyavula-scientific-sample.pdf" "$out/witnesses"
for input in cover scientific-sample; do
  for mode in default strict scientific; do
    /usr/bin/time -v -o "$out/$input-$mode.time" unshare -Urn python \
      scripts/measure_scientific_remediation.py "$archive/siyavula-$input.pdf" \
      "$out/$input-$mode" "$mode"
  done
done
```

Current real witnesses: p40 preserves four radical glyphs and nearby
raised/index/vector data without joining them; p41 loses attachment in
text-only diagnostic notation; p42 retains both groups and the fraction
bar, but not a converted fraction, and the region containing the split not-equals
overlaps surrounding text so its whole-block mapping was refused.
p121 retains triangle/path geometry and separate labels, not an
inferred relationship. p158 forms two grid candidates, with no generated
table or invented header. Raw glyph data and diagnostic Markdown are
not interchangeable.

The review follow-up replaced the 13 string-only controls with
13 authored two-page PDF pairs. Each comparison uses real glyph
geometry, a localized region on page 2 and emitted output byte ranges.
The negative arm injects an output mutation at the geometry-to-text
boundary. These are mapped transcription controls, not tests of
automatic formula or table interpretation. Real reference
checks: two mismatches, one not verified. Font mappings, arbitrary
fractions, root scope and table-cell attachment remain unqualified.
No scanned, non-PDF, or additional cross-domain real inputs were
qualified in this run; the authored controls are not a substitute.

## Measured Resources (0.4.0 draft baseline comparison)

Single instrumented run per cell, same interpreter and offline network
namespace. Wall excludes process startup; CPU is process time. RSS is
GNU time maximum, KiB. Job bytes include explicit retained staging.

| Input / mode | CLI wall s | CPU s | Pages/s | RSS KiB | Retained job bytes | Promoted Markdown / images bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cover baseline | 2.029 | 2.027 | 0.49 | 91,240 | 177,765 | 2,437 / 55,781 |
| Cover default | 1.977 | 1.971 | 0.51 | 91,488 | 177,761 | 2,437 / 55,781 |
| Cover strict | 0.195 | 0.188 | 5.12 | 84,708 | 10,992 | 2,142 / 0 |
| Cover scientific | 0.219 | 0.222 | 4.56 | 91,364 | 367,697 | 0 / 0 |
| Subset baseline | 1.046 | 1.050 | 7.65 | 93,284 | 39,911 | 12,340 / 0 |
| Subset default | 1.029 | 1.033 | 7.77 | 93,284 | 39,907 | 12,340 / 0 |
| Subset strict | 0.615 | 0.620 | 13.01 | 90,852 | 40,536 | 12,340 / 0 |
| Subset scientific | 0.586 | 0.556 | 13.65 | 94,052 | 182,341 | 0 / 0 |

Default Markdown and image files matched the baseline byte-for-byte.
Promoted cover content was 16.0% of the 363,804-byte source at baseline
and 0.6% in strict mode (Markdown plus published image bytes). The
458,877-byte subset's promoted content was 2.7% in either mode.
Retained diagnostic job size is a different denominator: the cover
scientific job was about 101% of its input, mostly duplicate receipts
and staging; it had no promoted content. Strict mode also skips table
classification and repair, so the timing delta is not attributable to
image suppression alone.
Cover baseline/default each had six `extract_image` calls returning
167,343 bytes plus 55,781 dictionary payload bytes; these counts include
repeated reads, not unique assets. Both opt-in modes on both inputs
reported zero of each. Baseline/default rendered 30 cover thumbnails
or clips and four subset clips; opt-in recorded none. Every run invoked
one adapter and recorded zero HTTP requests. The cover and subset
diagnostics retained 2,763 and 13,369 Markdown bytes respectively,
not published content. Scientific extraction plus regional QA took
73 ms (cover) and 183 ms (subset); largest serialized geometry pages
were 844,111 and 475,659 bytes respectively. The cover produced 633
candidate/unresolved regions, including many decorative vectors. The
8-page subset produced 245. Both counts predate the Nov 30 Slice B
change that also reports filled-only paths; a replay now reports more. These are **not** counts of true equations.
The 5 ms disk sampler can miss transients; actual peak disk and isolated
graphics inspection cost were not measured. This small run supports
neither peak bounds for arbitrary pages nor a corpus throughput forecast.
No GPU resource trace was taken.

## Current Scorecard

| Gate | Status | Scope |
| --- | --- | --- |
| ADTM-S01 | PASS | Retained Siyavula reproduced; historical delivered bytes still missing. |
| ADTM-S02 | PASS | Observed failure boundaries on the development subset. |
| ADTM-S03 | PASS | Historical scoped same-input adapter comparison; no new specialist claims. |
| ADTM-S04 | PASS | Native PDF CLI and API only; other combinations refuse. |
| ADTM-S05 | PASS | Image-positive cover and generated PDF; no output assets or active references. |
| ADTM-S06 | FAIL | Native diagnostic does not reconstruct source mathematics. |
| ADTM-S07 | FAIL | Grid geometry captured; semantically faithful tables not produced. |
| ADTM-S08 | NOT VERIFIED | Legacy furniture logic unchanged; wider precision not established. |
| ADTM-S09 | NOT VERIFIED | Mapped controls detect mutations; ordinary runtime coverage not established. |
| ADTM-S10 | PASS | Scientific profile offline and instrumented with no calls. |
| ADTM-S11 | NOT VERIFIED | Hard budgets, ungraceful termination retention and true peak disk unqualified. |
| ADTM-S12 | PASS | Exact retained inputs, baseline, output readback and bounded local replay. |
| ADTM-S13 | NOT VERIFIED | Versioned Siyavula development witnesses only; cross-domain real coverage missing. |
| ADTM-S14 | NOT VERIFIED | Held-out cohort deliberately untouched. |
| ADTM-S15 | PASS | Full local suite and two exact default-output comparisons. |
| ADTM-S16 | PASS | Unresolved regions recorded; entire scientific candidate withheld. No consumer opt-in. |
| ADTM-I01 | PASS | Native cover and instrumented image-bearing PDF prevent byte extraction. |
| ADTM-I02 | PASS | CLI and API use identical typed policy on native PDF. |
| ADTM-I03 | PASS | Classification and image QA skip data extraction; test spies enforce it. |
| ADTM-I04 | PASS | Incompatible backend load/invocation refused. |
| ADTM-I05 | PASS | Published structure and file inventory verified on measured inputs and controls. |
| ADTM-I06 | PASS | Same-path conflict, stale staging, timed-out worker, interrupted rename and job concurrency tested. |
| ADTM-I07 | PASS | Byte-identical default cover and subset; suite green. |
| ADTM-I08 | PASS | Actual p40/41/42/121/158 glyphs and vectors retained per page. |
| ADTM-I09 | PASS | Scientific diagnostic block mappings preserve exact raw glyph order/text; this does not recover source relations. |
| ADTM-I10 | PASS | Source-bound authored and rendered-source reference fixtures. |
| ADTM-I11 | NOT VERIFIED | Exact comparator qualified for mapped controls, not automatic structure discovery or broad detection. |
| ADTM-I12 | PASS | Actual mismatch and synthetic reference mismatch veto selection. |
| ADTM-I13 | PASS | Missing, clipped and unresolved scientific information stays quarantined. |
| ADTM-I14 | PASS | Incompatible and scientific no-winner paths publish no candidate. |
| ADTM-I15 | PASS | Versioned sidecar includes source, output and reference pins and withheld status. |
| ADTM-I16 | PASS | Zero scientific requests; judge, repair and extension entry points guarded in tests. |
| ADTM-I17 | PASS | Page-local raw geometry and RSS measured; receipt and result memory still grows with page/region count. |
| ADTM-I18 | FAIL | Full local, Linux and macOS suites pass. Full Windows suite remains red on the same 17 baseline tests; the 29 additional tests pass there. |

Next: independent review of the policy boundary, language-neutral
geometry and witness localisation. After approval, qualify a narrow
source-supported power/overlay reconstruction with independent semantic
references. No table-branch integration, holdout, training or release.

## Regression readback (0.4.0 draft)

The offline local package suite passed 694 tests. Linux and macOS each
passed 694 in fresh managed scratch with the complete public fixtures.
Windows passed 677 with the same 17 failing test IDs on both the
baseline and working tree (baseline 648 passed); all 29 additional tests
passed there. Those baseline failures cover Windows subprocess fixtures,
paragraph-repair hashes/newline handling, and local HTML image paths.
The initial managed rsync copy lacked the public text benchmark fixtures
excluded by the PRAI root filters. It was not used for a clean
cross-platform claim. Paired scratch logs record both archive digests.
An offline wheel build/install and retained-cover CLI smoke also passed
using the existing backend environment; the standalone test environment
lacked the setuptools build backend.

PRAI backend integration (pass/skip/xfail): local 5954/37/13,
Linux 5944/47/13, macOS 5942/49/13 and Windows 5819/172/13.
These are separate from the ADTM package runs. Skip reasons and the
Windows package failure IDs are in the retained logs. Source-tree
Ruff findings match the approved baseline exactly. All 152 Python
and package-metadata files were checked against the managed snapshot.

The new local evidence seal covers 154 files at
`~/prai-research-archive/adtm-scientific-remediation-20261129.Vz4m7m/`.
Detached SHA-256 of `run-manifest.json`:
`758ee316ecb25520d3800769f8e94824d3e9cb4139c3df970973f7c8368a7942`.
Full digest and inventory readback passed. No independent off-host
backup or historical consumer delivery readback is verified.

## Review follow-up (0.4.1 draft)

The targeted checks are:

```bash
PYTHONPATH=src python -m pytest -q \
  tests/test_scientific_pdf_paint.py tests/test_scientific_profile.py \
  tests/test_strict_extraction.py tests/test_tournament_orchestrator.py
```

The paint fixtures contain actual stencil images, shadings and filled
PDF rules. The thin bar above a denominator produces a fraction
candidate; a thick decorative rectangle is a diagram candidate instead.
Filled bars and a filled arrow report the same regions as a stroked
arrow. The publication race
test creates an empty directory after preflight and verifies that the
real native rename refuses it without changing its identity. The
existing concurrent-job and interruption controls still run.

Offline local ADTM and managed Linux/macOS: 709 passed. Windows: 692
passed; the 17 failing IDs are unchanged from the approved baseline.
The installed 0.4.1 wheel repeated both retained inputs. Default output
matched byte-for-byte and strict image-byte counters stayed zero. The
scientific candidate was withheld again; the prior scientific scope
limits and the Windows package grade remain applicable.

PRAI backend (pass/skip/xfail): local 5954/37/13, Linux 5944/47/13,
macOS 5942/49/13, Windows 5819/172/13. The local real mDeBERTa smoke
was not opted in. The 107-file local follow-up evidence is at
`~/prai-research-archive/adtm-scientific-review-20261130.PPt9ln/`;
detached manifest SHA-256 `d8847acbd7a57c903bf98b7289cbadaee574df03bdd59578fa9c0177f282f49e`.
Both local evidence seals were verified. No off-host backup was verified.
