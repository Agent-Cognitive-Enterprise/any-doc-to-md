# Scientific extraction integrity and strict Markdown-only processing

Status: urgent investigation and owner-review proposal, 2026-11-29. No
converter changes, production reprocessing, training approval or release.

This copy lives in PRAI's ADTM submodule. The measured table worktree is
not part of the transfer. The PRAI-pinned `56621d51` tree is the baseline
for any separately approved implementation. Results on the standalone
table branch, including default short-block loss and fabricated headers,
are not claims about the PRAI-pinned tree. The pinned tree already includes
conservative furniture filtering and defaults `min_text_len` to 1.

Use the [reviewer reproduction guide](scientific-extraction-reproduction.md)
for commands, pinned artifacts, adjudicated witness regions, holdout
reservations, and the undelivered consumer requests.

## Architecture and inspection boundary

ADTM 0.1.3 is a Python 3.11+ CLI/package (Apache-2.0). The base runtime
requires PyMuPDF (AGPL/commercial), PyYAML, Beautiful Soup and requests.
Optional adapters and their CLI/model terms remain separate; this plan
adds neither a default dependency nor a new converter. Existing routing,
schemas and licenses are described in the [tournament specification](multi-method-converter-tournament.md),
[adapter guide](../adapter-guide.md) and [README](../../README.md).
The public [GitHub issue list](https://github.com/Agent-Cognitive-Enterprise/any-doc-to-md/issues)
showed zero open issues at this cut; the
dirty table branch is not evidence of shipment or owner approval.

| Stage | Existing code and responsibility |
| --- | --- |
| Intake and dispatch | `cli.py`, `settings.py`, adapter base and tournament runner: profile, format, bounded invocation, per-adapter staging. The result records adapter execution, not scientific qualification. |
| Source extraction / interpretation | `pdf_converter.py`, `_pdf_extract.py`, `_pdf_blocks.py`, `_pdf_tables.py` on the table branch. Native PDF asks PyMuPDF for image-bearing dictionaries and separately extracts image bytes. It reduces spans to text, average font and block coordinates. Table detection is a separate path and is not proof of the emitted header semantics. |
| Canonical presentation | `_pdf_assemble.py` formats and orders blocks; the main branch has `_pdf_page_furniture.py`. Current formatters join prose lines and insert page separators; neither the formatters nor the generic repair path can recover discarded geometry. |
| Normalization and repair | `paragraph_repair/`, `fix_application.py` and adapter/image staging normalization. Preserve raw `index.md`; only accepted fixes produce `index_fixed.md`. Current image normalization does not reliably make Docling's absolute refs portable. |
| QA and promotion | `output_qa/{hard_gates,source_checks,scoring}.py`, tournament selector, audit and render stages. Layout/text checks precede selection; image count independently extracts image bytes. The LLM audit is optional and separate. Scientific defects must have their own non-compensable gates before selection in a scientific profile. |

## Evidence and exact baselines

- Remote `main`: `56621d51e7f0f35f16f3a745f49a66969633b830`, also the
  PRAI submodule checkout. Standalone working branch and remote
  `correct-tables-conversion`: `903898c37d94ab4a3224dade80b50252208c9b58`.
  Its table changes were already uncommitted (initial patch SHA-256
  `39623fb697889379936c3f5a43cfe60449cde5356bc58acf0b93be196cdb9bc1`).
  Do not treat the branch, dirty worktree, and main as interchangeable.
- RL reported the delivered attempt as ADTM `0.1.1+ge35c3b2a9f3c-tree-unverified`
  (`e35c3b2a9f3c2f5f9988052b859a9d4dd6155fc0` is available), inhouse + Docling,
  light audit, CPU. RL reports inhouse won at 50.0 and had no Markdown
  tables, versus 21 table rows on a separate 20-page Docling sample.
  RL's defect report was read locally, SHA-256
  `7d6386a43a6875ec44da3addffa2aec6fbf29975785e76fd9b498fa4a9e4e654`.
  Exact delivered bytes, remote worktree contents and original candidate
  reports were requested during the earlier investigation but not received.
  The new runs reproduce the defects independently, not those exact bytes.
- RL retained original: Siyavula Grade 10 Mathematics Learner English v11,
  535 pages, 7,089,873 bytes. Read the existing object, no source-site
  download or write: `s3://rl-artifacts/staging/oh/claude/2026-10-27-slice19/siyavula/2026/10/30/40240320-Gr10_Mathematics_Learner_Eng_v11.pdf`,
  SHA-256 `c85561eca415a2c4288388f313e0a62a5a25fc8a21c12b7351e13866cfe4453c`.
  Eight-page subset maps source PDF pages 39-44, 121 and 158 (1-based),
  SHA-256 `6bdab4c0a7a205b72086fb7831d7ce7b5fa16a1b14797f3fcc4f282772bd10f5`.
  Keep original, subset, rendered references and raw candidates external.

## Localised failures

| Source reference | Observed failure and earliest demonstrated stage |
| --- | --- |
| PDF p40 (printed 29), Worked Examples 16/17 | The visually checked source contains four indexed cube roots. PyMuPDF retains four root glyphs and four nearby horizontal drawing segments. Native Markdown splits the glyphs from their operands with blank lines and flattens the root index and powers; Docling preserves linear proximity but not scope or attachment. A candidate drawing segment is not proof of the relation; the visual reference is independent. |
| PDF p41 (printed 30), Worked Example 17 factor | The source has raised powers on both terms. The raw dictionary retains smaller raised `2` spans (CMR7, ~6.974 pt) with origins; `_extract_page_text_blocks` joins spans with plain spaces then drops the span metrics. `4 t 2` and `25 p 2` already exist before Markdown assembly and repair. `_fmt_block` flattens ordinary block lines further. |
| PDF p42 (printed 31), fraction rules and displayed example | Source shows stacked terms and horizontal fraction bars. Raw glyphs and horizontal drawing segments exist independently. At `min_text_len=1` the numerator `x 2 + 3 x` and denominator `x + 3` appear separately; at default 10 both disappear and the two prose fragments straddle a blank. Several numbered fraction fragments disappear the same way. Retaining small blocks is necessary but does not recover association or operator scope. Glyph extraction represents `≠` as separated overlay and equals components, before repair. |
| PDF p121 (printed 110), triangle | Vector lines, label positions and right-angle relation cannot be inferred from linear labels. The prose can be retained, but mark the visual dependency without claiming the diagram's inspection or answer can be replaced by text. |
| PDF p158 (printed 147), two tables, three logical rows each | Source visually shows two headerless, two-column tables. Main native emits zero pipe rows. The table worktree emits 10 pipe lines including two invented `amples:` / `Col2` headers and two Markdown delimiters. The example labels are outside the table in the source. Some cell spacing/glyphs are wrong. Docling emits both grids (eight pipe lines) but misrepresents each first data row as a header. MarkItDown emits many structural lines including diagram text grouped into a grid. Counting pipes is not cell fidelity. |
| PDF p39-44, margins and practice panel | Mixed number/title footers survive or change across branches; seven horizontal rules are generated at the eight-page assembly boundary, not extracted content. `40240320` branding/practice panels must not be stripped on lexical match; exercise navigation can be meaningful. Main already has `_pdf_page_furniture.py` and source-location receipts; the table branch instead still has heading repetition filtering. Reuse/integrate the main implementation; do not build a second cleaner. |

Reproduced loss is present in the original staged `index.md`, before
tournament repair and promotion. The raw block probes localise the native
loss independently of staging. Fresh native runs with repair auto
and off produced identical staged and final Markdown. Existing paragraph repair protects
several table/list shapes but should not be asked to infer a PDF formula
from flattened prose. The word-coverage hard gate passed the original
candidates *and* three independently nonempty mutations on main's staged
output (reversed two inequalities, removed 133 Unicode minus signs, removed
three multiplication signs). The paired untouched output also passed.
This is detection evidence, not a calibrated false-positive estimate.
Current inhouse won the new inhouse/Docling run:
Docling returned OK but was disqualified for three absolute image paths.
That reproduces a distinct selection problem, not the historical reason
Docling lost. Retain the absolute-path refusal; fix portable path generation
independently, never weaken the gate.

## Adapter matrix

All measured runs use the same eight PDF pages, `audit_mode=light`, normal
repair defaults, existing offline dependencies, no formula enrichment and
a Linux network namespace. Python 3.13 / PyMuPDF 1.27.2.3 on native runs;
Docling 2.154.0 from the RL local venv with cached layout/model files (the
adapter reported `unknown`; exact resolved model revisions not qualified).
Peak RSS is `/usr/bin/time -v` process/child high-water where available,
not peak aggregate worker RSS. Disk is retained output, not measured peak
temporary workspace. Cold/warm state was not controlled; no production ETA.

| Adapter / cut | Wall / peak RSS | Output observations | Strict no-image capability |
| --- | --- | --- | --- |
| Inhouse historical + main | 1.45 s each / 88,376 + 89,816 KiB | Zero pipe lines and image files on this subset. Math flattened, furniture retained in samples. | Native flag and extraction-call suppression are implementable, not present now. |
| Inhouse table worktree | 4.03 s / 91,696 KiB | 10 pipe lines; bad headers above; no image files on this subset. | Same; positive image control required. |
| Current inhouse + Docling | 54.32 s / 1,794,800 KiB | Docling stage 42.04 s; eight pipe lines, 11,085 image bytes; path gate disqualified it, not a fidelity score. Retained output 136 KiB. | Current wrapper explicitly exports `referenced`. A placeholder/export option alone does not prove bytes were never extracted; initially incompatible. |
| MarkItDown 0.1.5 | 7.39 s / 173,740 KiB | 99 pipe-start lines, zero image files, `(cid:...)` mapping failures and malformed equations. Retained output 104 KiB. | Candidate for narrower capability proof only; adapter creates an empty image directory today. |
| Marker / Unstructured | NOT VERIFIED | No applicable installed executable/module in the measured environments. Unstructured PDF wrapper currently requests `fast`, no table structure. | Incompatible pending separate explicit proof of options and artifact handling. |
| Pandoc | PDF not applicable | Installed CLI, but adapter is for structured formats, not PDF input. | Structured-format candidate, not qualified; default adapter creates an image directory and refs can survive. |

The reused full-fidelity cover page exported two image files (55,781
bytes) and two HTML image tags. It is an explicit image-positive control;
the absence of native image assets in the eight scientific pages is not
evidence that `--no-images` works. No optional model or adapter downloaded.
The repeated native table-worktree run produced byte-identical `index.md`.
The fresh comparison again disqualified Docling for three absolute paths.
Retained measurements and independently transcribed witness results are
in the reproduction guide. No new sample left the isolated namespace.

For local replay, use the externally retained eight-page subset and set
`PYTHONPATH=<exact-adtm-tree>/src`, `HF_HUB_OFFLINE=1` and
`TRANSFORMERS_OFFLINE=1`. Run `unshare -Urn python -m anydoc2md convert
<subset> --adapter inhouse --audit-mode light --output-dir <new-dir>
--json`; for the tournament add `--adapter docling` with the preinstalled
offline Docling binary in `PATH`. A separate adapter-only run selects
`markitdown`. The archive retains `.time`, both raw staging and promoted
outputs, `raw-geometry.json`, `adapter-readback.json`, and
`word-gate-negative-controls.json`. Page 42 evidence can be reproduced
from `get_text('rawdict')` without the image flag and `get_drawings()`;
compare `_extract_page_text_blocks(..., min_text_len=10)` with the same
input at `min_text_len=1` before calling the assembler. These are diagnostic
probes, not a public API or repository fixtures.

## Proposed versioned contracts

**Extraction profile.** `anydoc2md convert --no-images` maps to explicit
`image_policy="omit_strict"` in a typed options object at the CLI/config,
conversion API and `run_full_tournament` boundaries. It is independent of
`audit_mode`. Omitted argument
retains current full fidelity. Record effective policy, capability result,
and image-specific `not_applicable` reasons in additive versioned receipts.
Mark unsupported adapter/format/version combinations ineligible before
invocation; if all are incompatible, produce a structured refusal and no
promotion. Ludus profile must disable judge, LLM repair and extension
callbacks that can make external requests; historical profiles unchanged.

Native PDF calls `get_text(..., flags=TEXTFLAGS_* & ~TEXT_PRESERVE_IMAGES)`
and skips `_extract_page_images` entirely. Do not create an image directory,
extract blobs to count them, download remote HTML illustrations, or embed
paths/tags/data URIs. QA checks actual output and promoted tree, including
reused directories (only replace ADTM-owned artifacts). Keep captions and
body, with visual dependency markers in sidecar only. Track unavoidable
OCR/layout renders as a separate temporary metric; using a rendered page
as an exported figure is not an exception. Add spies for extraction/fetch
calls, asset-injection controls and isolation against stale adapter writes.

**Math representation.** Propose `scientific-math-latex-1` with escaped
inline `$...$` and display `$$...$$`, plus a separate evidence map keyed by
source SHA-256, source page, coordinates, ordered glyph IDs, baseline, font,
vector support and output byte span. Prefer authored MathML/LaTeX on native
structured inputs. On PDF retain raw glyph/line/drawing evidence before
cleaning. Emit narrow deterministic cases only with positive placement
and glyph evidence: raised/lowered character near unambiguous base;
fraction bar bounded to numerator and denominator; root glyph plus verified
overbar extent; overlay tied to the same operator. No punctuation guessing
or algebraic simplification. Ambiguous scope, matrices, piecewise systems,
chemical formula attachment, graphical glyphs and scans may be detected and
quarantined before reconstruction support. Protect identified region
boundaries during repair; raw adapter Markdown stays separately retained
for qualification. Validate delimiters, escaped literal dollars, and offline
rendering/roundtrip in FieldRAG and Ludus before enabling for consumers.

**Scientific QA and eligibility.** Use the same source identity but an
independent annotated reference (human-checked rendered page or authored
semantic structure); comparing one flattened stream to another is not a
scientific oracle. Freeze equation AST/token, sign/number/unit, attachment,
operator-scope and spatial-order assertions, cell row/column and header
paths, and protected furniture controls. Measure observed precision/recall
and unresolved rate before generalising; no compensating prose score.
Distinguish conversion success, structure validity, verified fidelity,
unresolved fidelity, and downstream training eligibility. A definite
scientific mismatch or an unlocalisable suspect region blocks automated
scientific use. A reliably localised issue may be quarantined only with
consumer opt-in and stable source/output ranges. Partial/uncertain regions
must not silently become complete data. Use proper Markdown tables only
where cells, headers and associations survive; rich span/header tables need
a reviewed interoperable alternative or an unresolved disposition. No
invented headers or reassigned table cells. Audit every furniture removal
with coordinates, rule version, text and positive evidence. Protect
chapter titles, equations, exercises, copyright and attribution.

## Ordered remediation slices

1. **Freeze development evidence and the table branch boundary.** Compare/merge only
   with owner approval. Preserve the existing table work; do not ship its
   rows as verified. Freeze original-page/region mappings, baseline outputs,
   and independent annotations including headerless tables and page 42.
   Request the historical RL artifacts and authoritative licensing for
   redistributed fixtures. Add positive diagram and non-furniture controls.
2. **Strict image policy and no-LLM profile.** Start with inhouse PDF, API,
   CLI, capability routing, normalization/promotion, `not_applicable` QA
   and receipts. Assert zero image read/fetch/export in a fresh and dirty
   output tree, zero references, preserved captions, zero judge requests,
   unchanged default. Refuse reuse of a destination with unowned image
   artifacts instead of deleting unrelated files.
3. **Geometry capture and scientific quarantine.** Preserve per-page
   glyphs/baselines/drawings, instrument the loss boundary, keep short
   scientific blocks, and put versioned math/table region markers into
   sidecar contracts. Keep deterministic repair away from unresolved blocks.
4. **Narrow reconstruction.** Qualify power
   and overlay attachment first, then fractions and roots with proven
   geometry. Keep unsupported attachment classes unresolved. Freeze
   lexical and AST comparisons against independent source annotations.
5. **Independent QA and selector guards.** Gate established critical
   corruption before prose scoring, and support no-qualified-winner. Run
   paired untouched and perturbed cases from the frozen rubric. Report
   false positives and unresolved exclusions separately. No fallback may
   silently promote an ineligible candidate.
6. **Table fidelity and furniture.** Verify actual cells/header ownership
   before table suppression; integrate main furniture code using correct
   page mapping and stable margin repetition. Test notices separately
   from in-body navigation; retain and receipt uncertain removals rather
   than deleting by an ambiguous pattern. Keep the pre-existing table
   branch separate until its false headers are resolved.
7. **On-demand routing and lifecycle.** Add per-job budget accounting,
   atomic promotion and explicit disposable staging retention. Check
   concurrent, interrupted and retried jobs; clean only ADTM-owned space
   after the downstream delivery receipt and never touch MinIO sources.
   Benchmark native-first routing against bounded specialist fallback.
8. **Held-out and consumer qualification.** Reviewer annotates reserved
   source regions without seeing candidate output, checks unchanged
   full-fidelity output on unaffected fixtures, then executes the frozen
   contract with Ludus and FieldRAG. Do not tune on the reserved set. No
   training delivery until eligibility and representation are agreed.

The order deliberately separates geometry/quarantine from reconstruction
and separates deterministic scientific guards from table changes. Start
building an independent oracle in slice 1; make it enforceable in slice 5
before widening the number of production-capable structures. No runtime
slice is authorised by this document.

Resource decisions: run native first with bounded page windows; profile
glyph/table pools, internal render count, peak RAM/VRAM and peak temporary
disk separately before proposing throughput limits. Budget the current
eight-page baseline (native below 100 MiB RSS, combined CPU Docling run
about 1.7 GiB); RL reported isolated formula enrichment about 48 s per
formula image, not independently reproduced here. Pay for heavier
recognition only on unresolved bounded regions. Store originals once in
MinIO, use per-job local scratch and keep compact receipts after successful
consumer delivery. Preserve selected failures separately. No 18 TB copy.

## Acceptance at plan cut

Historical only. The [approved Slices 1–3 implementation and current
scorecard](scientific-remediation-slices-1-3.md) supersede approval and
runtime-status statements in this investigation. Its evidence and
deferred reconstruction work remain unchanged.

| Gate | Result | Boundary |
| --- | --- | --- |
| ADTM-S01 | PASS | Actual retained Siyavula subset reproduced native notation/presentation failures and localised the first observed losses. Historical delivery later recovered and hash-verified in Slice C; exact worker tree remains unverified. |
| ADTM-S02 | PASS | Span flattening, short block rejection, header errors and selection behavior localised on the inspected regions. Other documents and all historical-worker internals remain unverified. |
| ADTM-S03 | PASS | Inhouse, Docling and MarkItDown ran on identical bytes; unavailable or inapplicable adapters disclosed. PDF subset only. |
| ADTM-S04 | FAIL | Current CLI rejects `--no-images`; strict API not implemented. |
| ADTM-S05 | NOT VERIFIED | No strict profile; full-fidelity cover is an image-positive control. |
| ADTM-S06 | FAIL | No source-supported reconstruction on the tested native math witnesses. |
| ADTM-S07 | FAIL | Actual p158 has two headerless tables; no tested adapter preserved both grids with correct cell and header semantics. |
| ADTM-S08 | NOT VERIFIED | Existing main furniture detector reviewed; precision on protected lookalikes and layout variants is unverified. |
| ADTM-S09 | FAIL | Current word gate admits all three deliberately corrupted outputs. |
| ADTM-S10 | PASS | Zero external LLM requests in offline light-audit sample runs. No scalable training-profile claim. |
| ADTM-S11 | NOT VERIFIED | Wall time and RSS measured; enforced job budgets, peak scratch and cleanup not qualified. |
| ADTM-S12 | PASS | Local subset, source tree, commands and repeatable native output pinned. Historical delivered output and binary environment are not independently verified. |
| ADTM-S13 | NOT VERIFIED | Actual Siyavula seed and reserved source windows identified; full versioned cross-domain corpus still missing. |
| ADTM-S14 | NOT VERIFIED | Reserved windows intentionally not evaluated. |
| ADTM-S15 | NOT VERIFIED | Default tests pass on the dirty table branch; no approved remediation exists to compare. The branch's header regressions are not accepted. |
| ADTM-S16 | NOT VERIFIED | Proposed region-level withholding contract has not been implemented or accepted by either consumer. |

Decisions before implementation: approve separate table-branch integration
after its red-team review; confirm fixture redistributability per edition;
confirm strict-profile sidecar and consumer refusal semantics; freeze the
protected fallback for unresolved math and complex tables; agree temporary
retention limits and maximum OCR/model spend. No fallback may fabricate
notation, widen rights or imply training eligibility.
