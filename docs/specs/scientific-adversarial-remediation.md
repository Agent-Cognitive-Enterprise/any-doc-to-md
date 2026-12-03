# ADTM Slice C: Post-review qualification

This records the 0.5.0 draft and its historical evidence. The
[Slice D re-review](#slice-d-re-review-051-draft) supersedes the
receipt and worker contracts described at that cut.

## Starting point and outcome

PRAI `c90e38187864e5d1a2a7a51614a53618e7a9bd89`,
`review/trace-rpa-v7-audit-draft`; ADTM main
`293e510d1c96d1f039ce606250be1ffb6b40caad`. Both started clean.
PRAI's gitlink stays at the reviewed ADTM revision. Working ADTM is an
uncommitted 0.5.0 draft. Approved historical baseline:
`9b7ec02ee587f8209ad1ab479004bdcb424d196e`. The independent start
disposition was REQUEST CHANGES, 11 PASS / 4 FAIL / 3 NOT VERIFIED.
The input's CI result is 720 passed/one warning as reported by review;
the results below are from this implementation session.

## Finding dispositions

| Finding | Work and evidence | Remaining boundary |
| --- | --- | --- |
| F01 | Strict auto audit renders in a private sibling directory; the selected inventory is pinned and validated after audit, with and without promotion. API matrix, failed-audit fallback, interruption and late-artifact tests use real rendering and deterministic judge doubles. | Legacy full-fidelity audit location and fallback behavior unchanged. A caller with write access can change files after the API returns. |
| F02 | CommonMark/HTML structural checks reject active resource attributes even without a filename extension, SVG/media/embedded and executable markup. Strict receipts have a closed per-file schema, duplicate-key refusal and common encoded-payload checks. CLI uses a restricted summary without arbitrary judge prose. | Not a browser sanitizer or a guarantee against steganography in legitimate text. Ordinary navigation links are not fetched; image-suffixed links and active resources are refused. |
| F03 | Capture raw glyphs, text paint sequence/opacity, clip bounds and page transform. Reconcile text traces by glyph and position; detect invisible and duplicate/conflicting layers plus uncertain clipping, opacity and later overpainting. Actual PDF paint controls cover all four outcomes. | Conservative, not complete rendering equivalence, OCR authentication, arbitrary blend/clip interpretation or rotated reconstruction. |
| F04 | Stream vector and glyph-region receipts to bounded scratch; use tile indexes for candidate comparisons. Tournament science uses a supervised, reaped process and explicit budget disposition. Real controls cover concurrent jobs, deadline, receipt, scratch and complexity limits. | Hard address-space cap only on Linux. Direct PDF converter is cooperative. Large JSON validation remains bounded by the receipt cap, not page-local. |
| F05 | Reference blocks must belong to the physical page and be contained by the witness; duplicate ownership, reversed or overlapping ranges, clipping and invalid UTF-8 boundaries cannot verify. Reconstructed records bind source hash, page, block/glyph ownership, byte range and transformation. | Literal mapping is whole-block; clipped/ambiguous fragments stay unverified. No sorted or merged repair. |
| F06 | Structural references validate the source relationship independently of literal matches; true raised vs baseline `x2` and attached vs detached combining slash are producing-path tests. Only the constrained output grammar may pass; empty math fragments are rejected. | No AST, CAS, general powers or mathematical reading-order claim. |
| F07 | The three requested ASCII examples are now candidates in real PDFs, with prose lookalikes as controls. Typographic and geometric signals remain separate. | Not complete language-independent detection; document coverage remains unverified. |
| F08 | Installed version is separate from SHA-256 of the executing package's Python source manifest, scoped Git identity/dirty state if available, and dependency versions. An installed distribution shadowed by modified source reports unchanged version but changed executable fingerprint. | Not a signed build attestation, interpreter/dependency byte inventory, or protection against source mutation during execution. |
| F09 | Paired clean archive runs compare the current package to the approved baseline; integration suite is reported separately. | Windows package failures remain a qualification blocker. |

Implementation files follow those boundaries: tournament `audit.py`,
`orchestrator.py` and `isolated_conversion.py` handle delivery;
`strict_images.py` / `strict_sidecars.py` validate artifacts;
`_pdf_scientific_geometry.py` / `_pdf_visibility.py` retain paint evidence;
`scientific_reference.py`, `scientific_structure.py` and
`scientific_reconstruction.py` verify and render the narrow witnesses;
`scientific_budget.py`, `_scientific_worker.py` and
`scientific_provenance.py` enforce or record operational context.
`tests/test_strict_audit_boundary.py`,
`tests/test_scientific_evidence_invariants.py` and
`tests/test_scientific_resources.py` drive producing-path controls.

## Scientific contract and resource policy

`scientific-pdf-geometry-2` retains source and paint evidence, with
visible, invisible, uncertain and conflicting glyph dispositions. A
visible classification means the scoped paint checks found no reason to
withhold, not that the original was re-rendered pixel-for-pixel. Stencil
masks, shadings and vector candidates remain unverified. Some conservative
checks withhold entire pages with unresolved clipping or form operations.

`scientific-source-reference-1` can carry an independent
`structure` object with `contract: scientific-structure-reference-1`,
`kind: raised_power` or `overlaid_inequality`, plus ordered `glyphs`
and `operands`. A power uses one ASCII alphabetic base and one digit.
The composite case requires literal equals and a combining long solidus
overlay, supported by paint geometry, between two single ASCII operands.
The whole uniquely mapped block must match its independent literal
reference. Annotation authorship is not authenticated by the file format.

### Bounded polynomial witness (0.6.0)

`kind: polynomial` extends the structural reference with independently
transcribed non-space glyphs and grammar tokens. The spatial parser composes
integer coefficients, variable factors, balanced groups, additive operators
and a leading equality. It attaches raised single digits only to adjacent
baseline variables. A candidate must match the reference tokens and the
entire mapped literal block, not just equivalent algebra. `power_owners`
records base and exponent positions in the ordered `glyph_ids` list.
The sidecar and staged Markdown checks refuse inconsistent owners, token
grammar and literal source bytes.

For an originally uncertain page, the reconstruction profile may replay a
bounded content prefix before a potential clipping or Form operation. Only
an exact paint-log and text-trace prefix can clear uncertainty, and later
overpaint is still checked against the full page. A shared operation's bbox
is never used as glyph ink when its font traces collectively own multiple
glyphs. This is not general PDF clipping verification, OCR authentication,
or a rotation/stack parser.

Run the opt-in real development test with
`ADTM_SIYAVULA_DEVELOPMENT_PDF=/path/to/sealed/siyavula-scientific-sample.pdf
python -m pytest -q tests/test_scientific_polynomial.py`.
The test verifies the eight-page input digest. Physical page 41 maps to
subset page 3; only that expression is verified, and the scientific run
still withholds published Markdown and consumer eligibility.

### Bounded fraction witness (0.7.0)

`scientific-fraction-reference-1` is a structural annotation inside the
unchanged source-reference envelope. It separately specifies the rendered
bar footprint, ordered numerator and denominator subtrees, and each
glyph run's tokens and source bounds. The annotation is not an input
to segmentation. The parser searches the witnessed rectangle using
visible glyph ink and page-local paint operations; it accepts a single
thin, dark opaque stroked line or filled rectangle as a bar only if both operands
are close, centered, nonoverlapping and independently parseable.
Every in-region glyph and drawing must be accounted for. Nested bars
must fit strictly inside their parent's horizontal span. Conflicting
layouts, unsupported paint, table-rule intersections, clipping that
cannot be cleared by paint-prefix evidence, and malformed nesting
produce no reconstruction. Geometry alone does not certify the
purpose of an isolated line between two rows; a source annotation is
required even when the geometry is unambiguous. White, transparent,
dashed or combined fill-and-stroke paths are not eligible. Dark paint
is a conservative filter, not proof of background contrast or a
replacement for the retained source render.

The `scientific-fraction-reconstruction-2` object in `scientific-quality-3`
binds one source/page, ordered UTF-8 output ranges, glyph IDs, and
recursive bar sequence numbers plus bounds. Indexed glyph bounds bind
each leaf to the side of its bar; its tokens preserve raised attachments.
Standalone receipt validation establishes consistency of the supplied
geometry, not its authenticity. Isolated CLI readback also checks the
staged literal bytes, the source and reference digests, and the tree
against the annotation pinned by the parent before conversion. Before
publishing a receipt with any fraction witness row, whatever verdicts
that row reports, the parent runs a
fresh, supervised worker from that source identity and a private copy
of the pinned annotation. It compares the rederived witness and
Markdown digest, not the first worker's reported geometry alone.
The comparison is type-exact (canonical JSON, so `true` is not `1`
and `4.0` is not `4`) and covers the whole receipt except wall-clock
`statistics.elapsed_ms`: every witness row, including non-fraction
rows, plus pages, regions, options, versions and provenance.
This checks tampered staging independently; it does not use an
independent PDF engine, establish pixel-level contrast, or sandbox
compromised processes running as the same OS user.
Structural verification runs even without `--reconstruct-math`; that
switch controls whether the reconstruction is recorded. In
verification-only mode, supplemental paint-prefix evidence is used
only for the fraction comparison. The ordinary page risk regions and
other witnesses use the unaltered evidence view. No fraction LaTeX is
written to Markdown or qualified for distribution.

The replay uses the same page, geometry, scratch, receipt and worker
memory limits, and only the time remaining after the first pass.
Invalid, unreadable, oversized or source-mismatched references are
reported before launch, with CLI exit 2. Replay refusal withholds the
diagnostic and leaves an error in the result receipt.
Because every fraction row is replayed, any run with a fraction
annotation converts the whole document twice; on inputs whose first
pass uses more than about half the time budget the replay is refused.

Strict receipt validation closes row verdicts (`status`, `mapping`,
`literal`, `structural`) to `PASS`, `FAIL` and `NOT VERIFIED`. The
document-level `execution`, `structure`, `image_fidelity`, `disposition`
and `reason` must equal the diagnostic-only values, and
`scientific_fidelity` must be `FAIL` exactly when a row failed.
Statistics counts must be non-negative integers and `elapsed_ms` a
non-negative number representable as a finite float64; `elapsed_ms` is the one field the replay
does not compare. Receipts without any fraction witness are not
replayed at all, so all their fields (rows, pages, regions, options,
versions and provenance) remain worker-reported, subject only to the
strict schema. Executable provenance is part of the comparison, so a
source-tree change between the two runs (or a timed-out `git` probe
in one of them) refuses publication rather than mixing evidence.

Limits: 80 glyphs per witness, depth 3, at most 7 bars and 64 fraction
annotations per input. The existing worker time, memory, page items,
geometry bytes, receipt and scratch budgets are unchanged. This is not
automatic detection beyond annotated regions, general PDF clipping
equivalence, table reconstruction, or whole-document qualification.
The overlapping equation chain later on physical page 42 is not covered.

Permanent retained-document gate: set
`ADTM_SIYAVULA_DEVELOPMENT_PDF` to the sealed eight-page PDF and run
`python -m pytest -q tests/test_scientific_polynomial.py tests/test_scientific_fraction.py`.
Physical pages 41 and 42 map to subset pages 3 and 4. Generated PDFs
cover both fraction paint forms and nesting without the retained source.

### Expression sequences (0.10.1)

`scientific-chain-reference-1` describes an ordered list of existing
spatial operands, a relation between each pair, optional aligned
continuation, and an optional detached, fenced single relation.
`scientific-chain-reconstruction-2` additionally records physical glyph
indices, relation anchors, and per-glyph origin and font-size claims.
It replaces the unpublished chain v1 draft; the reference contract
is unchanged. Leaf polynomial grammar supplies
grouping, implicit multiplication, signed operands and powers. Operand
fractions and radicals retain their existing recursive ownership rules.
These contracts do not implement arbitrary products mixing neighbouring
spatial objects, typography with ambiguous reading order, or general
multiline expressions.

The parser separates horizontal operands by relation ink boxes. A single
continuation must align with an earlier relation, have an empty left
operand and occupy a disjoint lower band. A parenthesized restriction
must be detached on the last baseline. A split not-equals requires an
adjacent zero-advance combining slash on the same origin, size and
paint operation as equals. Either glyph order is supported and retained;
the equals glyph anchors layout. Every glyph and eligible rule in the regional tree is owned
once; structural verification checks the authored sequence and supervised
replay checks the same engine's output on the pinned source. Literal
ranges follow stable PDF extraction order, not the LaTeX reading order.
The receipt preserves the semantic wrap as a relation index.

These thresholds were calibrated on one retained display, not on a
representative corpus. Same-row baselines and qualifier glyph baselines
use 0.17 em, measured from the earliest chain relation or the opening
fence respectively. The fence baseline must be within 0.17 em of the
last chain relation. The continuation must be within 0.15 em horizontally
of an earlier relation and 1.1 to 4 em below the first baseline, with a
cut 0.03 em above the lower relation's box. The qualifier needs a
1 em gap from the preceding content on its baseline, with 0.02 em
inner fence margins. The layout only proposes a condition; the pinned
annotation confirms the relationship.

Standalone readback applies the same row and qualifier geometry tests
to the claimed glyph layout, and checks adjacent overlay geometry and
unique fence ownership. Reused fences and relation glyphs, and each
failed qualifier rule, are reported with distinct errors. Readback does
not bound a claimed origin by its glyph box: hinted ink boxes put some
legitimate minus signs and parentheses more than 0.25 em from their
origin, and a self-claimed font size would scale any such bound. It
cannot authenticate origin, font size or paint against the PDF. The CLI
separately binds raw glyph order to staged bytes and replays all spatial rows from the pinned source with the same
engine.

The retained page-42 display has no cancellation marks; unsupported
overlays, cancellation marks and competing bars withhold structure.
Raw source paint remains recorded in unresolved regions. The printed
domain restriction is kept as a condition, not inferred from the operands.
No algebraic simplification, publication, OCR or training eligibility.
The no-reference discovery experiment proposes coordinates only, never
verified expressions.

Qualification combines all seven retained witnesses:

```bash
ADTM_REQUIRE_NATIVE_OUTLINE=1 ADTM_SIYAVULA_DEVELOPMENT_PDF=/path/to/sealed.pdf \
  python -m pytest -q tests/test_scientific_radical.py tests/test_scientific_chain.py
```

The diagnostic CLI also rejects unsupported bindings before staging when
the flag is set. Check the quality receipt's `pymupdf` field rather than
inferring the binding from dependency constraints.

### Bounded radical witnesses (0.9.1)

The authored radical reference pins sign/index bounds, the vinculum and
the radicand tree. Exact UTF-8 glyph ranges can cross PDF blocks without
including nearby prose. Origin-based fallback only maps literal text;
it does not establish rendered containment or structural validity.

On PyMuPDF 1.27.2.2, the referenced-page vector pass takes the glyph ID and
effective transform from native text paint, matches the font program's
digest to one embedded PDF resource, and binds the operation to the text
trace. A sampled point evaluated on an actual line or cubic contour must
lie strictly inside the horizontal stroke near its start. Sheared or
rotated stroke transforms are withheld, since a horizontal projected
centerline does not establish axis-aligned cap geometry. The padded
paint box and font metrics cannot prove contact. Sampling may withhold
valid contact; it is not a general curve-intersection solver.

Only one later dark opaque stroke can own that contact. Other potentially
overlapping paint withholds qualification. Later text is checked against
the sign contour using individual native glyph bounds, including later
glyphs in the same paint operation. An unknown glyph in a potentially
overlapping run or any later Type 3 text refuses certification. MuPDF
derives Type 3 glyph bounds by running the charproc; this rule does not
rely on those bounds. Tests isolate the rule for filled text (with
misreported Type 3 bounds), stroked text and Type 3 sign candidates;
Type 3 text painted before any sign does not refuse. The outline path can clear
the sign's uncertain flag only for the selected join. Unresolved clipping,
groups and rotated pages withhold structure.

The comparison pass accepts unfiltered or plain Flate font streams,
preflights the reported encoded length and caps Flate output at 2 MiB
per font. An embedded program that cannot be compared withholds the
page's outline evidence rather than making another font look unique.
Up to 64 resources, 80 outlines, 256 commands per outline and
2,000 later glyph checks are considered per page. The page item budget
also charges the paint log and native text glyph visits; the pass asks
MuPDF to abort when that budget is exhausted. These are work and
decoder bounds, not a native heap guarantee. The initial PDF engine
load and operations between callbacks remain subject to the supervised
worker's process limits where available, not Python's font decoder cap.

The joining tip can extend slightly past an operand's metric left edge
without overlap of painted ink. The parser permits at most 0.04 em of
join-side metric overlap, up from the model's 0.02 em, while retaining
the bar-span and native paint checks. This allowance does not authorize
overpainting or relax sign-to-rule contact. Generated tests cover both
sides of the cutoff at two font sizes. The cap is calibrated, not
derived: the four retained CMEX/CMSY signs measure 0.0199-0.0203 em and
0.04 em is about twice that. It is unvalidated on other fonts.

The retained CLI gate verifies all four CMEX/CMSY page-40 roots and the
page 41/42 witnesses. The sign boxes were measured from Poppler's
positioned SVG contours, separately from ADTM, with one uniform margin
for renderer variation. No external human re-annotation is claimed.
Generated PDFs cover contact, detachment, competing rules, lower-sign
overpaint and unequal axis scaling. Only stroked vincula qualify;
filled TeX rules remain unsupported. The dependency is not pinned and
the runtime withholds structure on other bindings, including legacy
fitz-only installs. Generated tests that need native evidence skip with
an explicit reason on other bindings, so the default `python -m pytest -q`
stays usable; binding-independent controls (runtime withholding, legacy
import, font decoding) always run. Qualification runs must set
`ADTM_REQUIRE_NATIVE_OUTLINE=1`, which turns those skips into failures:

```bash
ADTM_REQUIRE_NATIVE_OUTLINE=1 \
ADTM_SIYAVULA_DEVELOPMENT_PDF=/path/to/sealed.pdf \
python -m pytest -q tests/test_scientific_native_outline.py \
  tests/test_scientific_radical.py
```

The Dec 3 Slice 7 comparison qualified the two exact PyMuPDF
`manylinux_2_28_x86_64` wheels for 1.27.2.2 and 1.27.2.3. It held ADTM
source and other dependencies constant and compared retained contours,
transforms, contact, structural verdicts and discovery evidence.
The comparison does not qualify macOS, Windows or Linux arm64 wheels.
Starting with ADTM 0.12.3, the newly admitted 1.27.2.3 binding is
enabled only on Linux x86_64; from 0.12.4 it also requires glibc, because
only the manylinux wheel was compared. The pre-existing 1.27.2.2 gate is
unchanged; that does not extend this comparison to other platforms.
On managed Linux, verify the installed files against the qualified
wheel before rollout; a platform and version match is not a binary
attestation.

PRAI's `prai_remote test <host> adtm` preset does not set the variable,
so a managed host on another binding reports skips, not failures.
The opt-in retained gate always fails on unsupported bindings. PRAI
declares `PyMuPDF>=1.26.0`; confirm a qualified exact binding on each
host before relying on native radical evidence there.
Nested roots and
mixed fraction/root trees are covered by model tests. No rasterization
or mathematical OCR is used.

The radical receipt retains glyph ranges and records the font xref and
digest, glyph ID, transform, contour digest, paint and stroke order,
stroke width and contact point. Ordered glyph slices have no separator.
Composite fraction extents still use raw path bounds with child
extents; split and overlap checks include stroke padding. Spatial parsing
is limited to 80 glyphs, seven rules and three spatial levels per witness,
and 64 spatial annotations per input. Adjacent roots require disjoint
witnesses. The same PDF engine replays the entire receipt, excluding
timing; this is not independent pixel-level paint certification. The
receipt schema checks shape and internal geometry only, not PDF hashes
or contours independently of that replay.

`scientific-quality-3` distinguishes raw extraction, mapping, literal
and structural status. After all three regional checks pass, optional
`--reconstruct-math` records `scientific-reconstruction-1` (or
`scientific-fraction-reconstruction-2` and
`scientific-radical-reconstruction-1` for spatial witnesses), including
the checked LaTeX expression and its source basis. Markdown in staging
remains literal; the expression goes only in the quality receipt.
Document coverage and consumer eligibility remain withheld. An exit 1
still means no qualified winner; `diagnostic_completed` distinguishes a
complete diagnostic from a failed or resource-limited job.

The typed default budget is a transitional discovery profile: 64 MiB
source, 256 pages, 24,000 counted page items, 8 MiB serialized geometry
per page, 8 MiB receipt, 24 MiB worker scratch, 90 s wall time and
1 GiB Linux worker address space. The supervisor uses the earlier of
the requested adapter timeout and the budget timeout. A Linux address
space limit bounds native allocations but is not an RSS guarantee.
Time and complexity checks in the direct native converter are
cooperative. A resource refusal publishes no candidate; temporary
partial Markdown is removed by the tournament. The adapter receipt
retains the refusal message. The scratch cap covers the scientific
worker's own spool, literal output and receipt, not generally all
external staging copies or unrelated disk consumers.

## Historical and real witnesses (pre-0.6.0)

Recovered delivery files both rehashed locally:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `document.md` | 647,761 | `b0734d2f6d852466d94d9e99b8098ceb382f007921237ef7a44289ae475b1e73` |
| `manifest.json` | 3,148 | `3f42c994293a48f1126637eedaf70968a7e35d8de9ced252cfa3c6c5ff95dd20` |

Exact original worker tree and conversion reproducibility remain
unverified. Approved baseline and current default Markdown/images are
byte-identical on the cover and eight-page development subset. The
approved baseline had no scientific mode. Reviewed/current diagnostic
input is identical. For 40/41/42/121/158, raw glyph and vector evidence
remains present; radical attachment, the multi-term expression, fraction,
graphical exercise, and headerless table semantics are not reconstructed.
The p41 raised-powers and p42 fraction literal witnesses still FAIL;
the p42 inequality's whole-block mapping remains NOT VERIFIED. Only
the independent authored fixtures positively qualify individual
expressions. The reserved cohort was not opened.

## Implementation gates

| ID | Status | Basis |
| --- | --- | --- |
| I01 | PASS | Strict native raster/mask omission tests and retained inputs. |
| I02 | PASS | Native PDF CLI/API and both promotion modes exercise the same policy. |
| I03 | PASS | Strict native and QA spy tests; no image-byte count extraction. |
| I04 | PASS | Unsupported adapters refused before invocation. |
| I05 | PASS | Scoped renderer, validated strict file inventory, and active resource/receipt controls. |
| I06 | PASS | Real publication race, late writes, concurrent jobs and supervised science deadline. |
| I07 | PASS | Exact paired default comparison and scoped backend regression. |
| I08 | PASS | Real retained native glyph/vector evidence and authored paint controls; not full rendering fidelity. |
| I09 | PASS | Literal protected blocks retained; ambiguous layers and shapes recorded, not promoted. |
| I10 | PASS | Independent source-pinned literal and narrow structural references. |
| I11 | NOT VERIFIED | Narrow structural negatives work; broad detection coverage remains unverified. |
| I12 | PASS | Hard pre-score scientific veto retained. |
| I13 | PASS | Invisible, clipped and conflicting evidence cannot qualify; no document release. |
| I14 | PASS | No scientific winner, including successful individual diagnostic reconstruction. |
| I15 | PASS | Versioned receipts bind input, reference, output and executable-source identity. |
| I16 | PASS | Offline scientific path with no judge/callback/LLM; ordinary strict auto remains optional. |
| I17 | NOT VERIFIED | Budgeted worker demonstrated; portable hard RSS and complete peak disk not established. |
| I18 | FAIL | Windows full package qualification is unresolved; compare paired failure IDs and signatures. |

S-series: S01 PASS, S02 PASS and S03 PASS within original investigation
scope; S04 PASS and S05 PASS for strict native PDF; S06 NOT VERIFIED
beyond authored reconstruction witnesses; S07 FAIL (no faithful table
reconstruction); S08 NOT VERIFIED (furniture precision not requalified);
S09 NOT VERIFIED (coverage); S10 PASS (scientific path); S11 NOT VERIFIED
(portable job bounds); S12 NOT VERIFIED for general reproducibility
(historical worker missing); S13 NOT VERIFIED (cross-domain corpus);
S14 NOT VERIFIED (holdout untouched); S15 PASS in paired default scope;
S16 PASS (explicit quarantine, not consumer activation).

## Reproduction

Run from the ADTM package root using the managed test interpreter:

```bash
export PYTHONPATH="$PWD/src" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
out=$(mktemp -d)
source="$HOME/prai-research-archive/adtm-scientific-investigation-20261129"
unshare -Urn python -m pytest -q
unshare -Urn python scripts/replay_siyavula_witnesses.py \
  "$source/siyavula-retained.pdf" "$source/siyavula-scientific-sample.pdf" "$out/replay"
unshare -Urn python scripts/measure_scientific_slice_c.py "$out/stress" 24 2000
unshare -Urn python scripts/measure_scientific_remediation.py \
  "$source/siyavula-cover.pdf" "$out/strict" strict
```

To replay each baseline, archive its pinned Git revision into a fresh
directory and point `PYTHONPATH` to that archive's `src`. Use the same
interpreter and fixtures, fresh per-run output, and the current measurement
script. For a scientific reconstruction replay add `--reconstruct-math
--scientific-reference "$out/replay/reference.json"` to the scientific
CLI. For a positive control run
`pytest -q tests/test_scientific_evidence_invariants.py`.

## Measured resources

Linux, Python 3.13 and PyMuPDF 1.27.2.3, same offline interpreter and
inputs; three runs per cell.
Conversion wall seconds are median [minimum, maximum]. Numbers are not
production throughput; host load varied during the run.

| Input / mode | 9b7ec02e | 293e510d | Slice C |
| --- | ---: | ---: | ---: |
| Cover default | 2.029 [1.986, 2.087] | 3.138 [2.085, 3.258] | 2.037 [1.974, 2.341] |
| Cover strict | unavailable | 0.190 [0.190, 0.299] | 0.399 [0.305, 0.406] |
| Cover scientific | unavailable | 0.226 [0.217, 0.228] | 0.762 [0.709, 0.779] |
| Eight-page default | 1.051 [1.047, 1.065] | 1.050 [1.035, 1.076] | 1.160 [1.097, 1.264] |
| Eight-page strict | unavailable | 0.632 [0.625, 1.200] | 0.668 [0.668, 0.688] |
| Eight-page scientific | unavailable | 0.658 [0.575, 1.241] | 1.104 [1.099, 1.154] |

The three eight-page reconstruction diagnostic commands took 1.48–1.58 s
end-to-end, including startup and reference validation; none of these
real witnesses falls in the two supported reconstruction shapes. QA's
added paint inspection, source fingerprint and subprocess startup
contribute to increased scientific cost. Strict wall differences are
not explained by image omission alone: strict still dispatches different
classification and repair work and now verifies the output inventory.
Default exported Markdown/images were byte-identical. CPU and RSS raw
measurements are in the logs; parent-process CPU in the legacy harness
does not measure supervised worker CPU.

| Generated workload | Wall s | CPU s (user + sys) | Peak RSS KiB | Sampled job bytes | Receipt bytes | Regions / disposition |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1 page x 2,000 | 1.671 | 1.01 | 82,180 | 517,709 | 253,759 | 2,000 diagnostic |
| 8 pages x 2,000 | 2.590 | 2.16 | 94,116 | 4,087,415 | 2,019,610 | 16,000 diagnostic |
| 24 pages x 2,000 | 5.332 | 4.73 | 124,740 | 12,367,939 | 6,115,851 | 48,000 diagnostic |
| 64 pages x 2,000 | 4.558 | 3.01 | 82,688 | 348,252 | 0 | receipt limit |
| 1 page x 13,000 | 1.142 | 1.00 | 95,548 | 36,781 | 0 | complexity limit |

The worker path took 0.724–4.079 s in these runs (adapter wall time
includes child startup/reap). Sampled job bytes include retained files
and miss unlinked spool storage and sub-10 ms transients; the low
64-page sampled figure is not actual peak disk. RSS still rises with
accepted receipt size, because validation reads a capped receipt. The
64-page and dense-page refusals demonstrate bounded failure, not a
constant-memory scaling proof. The 8 MiB cap admits the 48,000-region
case while rejecting larger inputs; it is not evidence that this is the
optimal budget for all documents.
Repeated after the final short encoded-media guard, the 24-page case
retained the same 48,000 regions and 6,115,851-byte receipt in 6.14 s
wall (3.18 s adapter time). The full timing matrix predates that guard;
the final offline strict and scientific replays are also retained.

## Package and integration verification

The final source archive SHA-256 is
`8f7ee7aaab730fae1c5f781be296854728ef4a9a22d448b1320e29c6adeed07a`.
Readback matched all 166 Python and package-metadata files. Local,
managed Linux and managed macOS package suites each passed 777 tests
(macOS: five warnings). Windows passed 760 and failed 17, paired with
648 passed / 17 failed on `9b7ec02e`. Failure IDs, concise diagnostics
and substantive assertions/exceptions match. One rendered traceback
contains new result dataclass fields, but reports the same missing
`index_fixed.md` assertion. The initial Slice C run exposed an
additional Windows legacy startup/timeout deletion race; the final
code serializes that ownership cleanup and the final pair passed
that test. No unrelated inherited Windows fixes were made.

The final source archive passed 15 focused PRAI integration tests
locally and on all three managed hosts. The broad backend presets were
launched before the cleanup-lock and short-encoded-media fixes, so they are supplementary,
not a full backend run on the exact final snapshot.
Supplementary backend pass/skip/xfail: local 5954/37/13, Linux
5944/47/13, macOS 5942/49/13, Windows 5819/172/13. All completed.

The separately installed 0.5.0 wheel replayed all real development
witnesses offline with PyMuPDF 1.27.2.2. It identified installed metadata
0.5.0, a source manifest fingerprint, and no Git provenance instead of
inventing a revision. Wheel SHA-256
`81b551ef3ee3b68ec8b8c7875f7382e54a820ef97423cdc66f71960653baa7c8`.
Reviewed/current/installed receipt hashes, page-by-page geometry
counts and tested source digest inventory are recorded in
`qualified-source-and-witness-readback.json`. Current source-run
quality receipt SHA-256
`6284b842d3b1694894807dab5fca135c942722d238db7c619751201393280527`;
installed-wheel quality receipt SHA-256
`2607ee64499ea3041efbe5ef9894c0ac97ec0d24adfb03d402118852d3b9a27d`.

Local evidence:
`~/prai-research-archive/adtm-scientific-slice-c-20261130.OlFD24/`.
Detached `run-manifest.json` SHA-256:
`3563496f32162a4894e9df170c1851c9965c533b5c33f37a896c0b3ed67334fe`.
All 766 entries verified. `historical-inventories.json` records the
453-, 53-, 154- and 107-entry historical inventories and their verified
detached pins. No existing archive modified; no off-host backup verified.
New source, tests, scripts and Markdown are intended repository files;
run snapshots, receipts and binary artifacts remain external.

## Slice D re-review (0.5.1 draft)

| Finding | Resolution and regression |
| --- | --- |
| 1: Long source URLs and paths | Strict sidecars no longer reject tokens based on length or case-insensitive base64 prefixes. Check explicit media data URIs and decoded media signatures, including short encoded SVG. The regression generates a repeated long URL footer, verifies the removal receipt through the API, and converts the same PDF through the CLI. An ordinary long failure path still reaches the result receipt. Structural rejections identify the sidecar and rule, and detected unsafe values name the field without echoing payload data. |
| 2: Implicit worker imports | Launch with Python's safe-path option `-P`, a fresh private working directory, the resolved ADTM package root and deliberate absolute dependency roots. Do not inherit empty, relative, or caller-directory import roots. The producing-path test puts fake modules beside the input and checks a real supervised child. This does not sandbox explicitly supplied absolute dependency paths or installed Python startup customizations. |
| 3: Final backend runs | Verify the exact synchronized ADTM code and package metadata before and after the full backend preset on the three managed hosts. Use the same frozen code for the local backend suite. |
| 4: Receipt-only math | The current `scientific-quality-3` contract uses `receipt_math_emitted`. It is true exactly when there is an accepted regional reconstruction recorded in the receipt; no reconstruction is inserted into diagnostic Markdown. |
| 5: Rejected diagnostic receipt | Only an unmodified staged diagnostic that independently passes inventory, schema and binding checks may be copied. Missing or changed output results in an explicit refusal; `diagnostic_completed` stays false and no quality receipt is copied. `diagnostic_markdown_sha256` identifies the staged literal artifact, never a published `index.md`. The staging artifact is ephemeral unless the caller provides a staging directory. A valid withheld scientific diagnostic still exits 1 and can return a receipt; no scientific candidate qualifies. |
| 6: Reconstruction field types | Verify a source digest, typed physical page and unique ordered glyph identities belonging to the named block and line, scoped literal range and output grammar. CLI publication also independently checks that parsed reconstruction operands match the staged literal bytes. Tests corrupt the grammar, operands, digest, page and glyph indices after real conversion. |

The audit helper and glyph visibility check use at most five
parameters. The orchestrator uses the classifier's explicit unassessed
entry point. Provenance describes source files read on disk, not
attestation of loaded bytecode. Raster paints use their actual bounds
and order: a disjoint image no longer withholds every glyph on its
page, while overpainted glyphs remain uncertain. Form XObjects and
unresolved clipping are still conservative, not full PDF rendering
equivalence.

Reproduce the fixes from the package root:

```bash
PYTHONPATH="$PWD/src" python -m pytest -q \
  tests/test_slice_c_receipt_review.py tests/test_strict_audit_boundary.py \
  tests/test_scientific_profile.py
```

The long-URL and child-import tests both fail on the sealed Slice C
source snapshot and pass on Slice D. The prior 766-file seal is
historical evidence, not final-tree regression evidence.

Slice D package regression: 789 passed locally, on Linux and on
macOS (five warnings there); Windows 772 passed and 17 failed. The
approved Windows baseline passed 648 and failed 17. Failure identities,
summary descriptions, and normalized primary assertion/exception lines
match; see `windows-failure-comparison.json`. The Windows package gate
remains FAIL; broad scientific detection and portable hard resource
limits remain NOT VERIFIED.

The offline 0.5.1 wheel replay had zero extracted/exported image bytes
in strict mode on both retained inputs; default Markdown and image bytes
match the approved baseline. The eight-page scientific replay retained
two reference mismatches and one unsafe mapping and delivered only a
valid diagnostic receipt. The installed wheel SHA-256 was
`5e7dd2177c65555f8ccffc0fb2a3d9acadb7dae8249557e3d0736c0011a3a2a4`.
No held-out source was accessed.

Full PRAI backend on the exact Slice D source:

| Environment | Passed | Skipped | Xfailed |
| --- | ---: | ---: | ---: |
| Local Linux | 5954 | 37 | 13 |
| Managed Linux | 5944 | 47 | 13 |
| Managed macOS | 5942 | 49 | 13 |
| Managed Windows | 5819 | 172 | 13 |

Every managed host verified the 167-file source and metadata inventory
before and after the run, and the backend interpreter resolves this copy.
Manifest digest `64c9b67359f2b0e662c8c338e808402b4c9340619ce3401d91c5c9b45353fb86`.
The real mDeBERTa smoke was not opted in. This closes the exact-final-tree
backend verification gap without regrading inherited Windows package failures.

Slice D evidence: `~/prai-research-archive/adtm-scientific-slice-d-20261130.BItLOZ/`.
Detached `run-manifest.json` SHA-256 `0650b1e416bb43c432075335c3d6a05ed5fbbe7c07a69502908b42a1bf9c84a7`. All 106
entries verified. The prior Slice C seal is intact; no off-host backup is
verified. The new test source and documentation are intended repository
files; PDF outputs, wheel-build logs and test artifacts remain external.

## Slice E re-review residuals (0.5.2 draft)

The Slice D guard decoded each base64 token only from its first
character and padded it to length. A one-character prefix shifted a
payload off alignment, and an odd length raised a padding error that
skipped the token, so `"x" + base64(PNG)` passed. The guard now does
three things:

- Each token is stripped of padding, mapped to the standard alphabet and
  decoded at all four alignments, using only whole 4-character groups.
  Media signatures are searched anywhere in the decoded bytes.
- One to three `=` or whitespace characters between base64 characters
  are removed and the text is scanned again. This catches mid-token `=`,
  newline splits, 4-character chunking, MIME CRLF wrapping and CRLF plus
  a folding space, which standard decoders ignore.
- An RFC 2397 data URI is refused when an unbroken header runs from
  `data:` (not preceded by a letter) to `;base64,`. The header can
  include parameters such as `;charset=utf-8` and can be at most 256
  characters. RFC 2397 headers contain no whitespace, so prose such as
  `data: below; base64, ...` and `metadata: x; Base64, y` is not refused.
  The lookback stops at the previous comma or at 256 characters,
  whichever is nearer, which keeps the scan linear.

Signatures are PNG, JPEG (including a fill byte), GIF, TIFF, PDF, WebP,
BMP and SVG. Every signature except JPEG has at least four fixed bytes.
JPEG has three fixed bytes plus a marker or fill byte, about 26 bits.
Random base64 can therefore match, and ordinary text can in principle.

In round 1 the implementer swept 205,010 paragraphs from repository
docs and source, `/usr/share/doc` and the Python standard library. After
the round-2 fixes, a sweep of 164,905 paragraphs from the same sources
without the standard library found only the same literal
`data:...;base64,` strings and real payloads in the new test file.
There were no rejoin-pass or signature false positives. Zero of 704
archived strict receipts (`removed-blocks.json`, `adapter_result.json`,
`scientific-quality.json`, `omitted-visuals.json`, `anydoc2md-result.json`)
were rejected. The independent SABRE reviewer separately found no new
false positives in 247 MB of text and 200,000 dictionary-word paragraphs.
100,000 paragraphs of random identifiers gave 3 matches, which is
essentially random base64.

Validation times:

| Input | Seconds |
| --- | ---: |
| 6,115,872-byte 24-page receipt, Slice D guard | 0.76 |
| Same receipt, this guard | 1.36 |
| Adversarial 8 MiB short-token receipt (worst case measured) | 3.5 |
| 7 MiB of repeated `data:` or `;base64,`, with or without commas | 0.6–1.0 |

Hex encodings, base32/ascii85, payloads split by other characters or by
four or more separators, and raw SVG markup remain out of scope. Text
such as `xdata:;base64,...` is not a data URI; its payload is still
token-scanned. This
is not a steganography guarantee.

`tests/test_strict_encoded_media.py` covers:

- offset, padding, rejoin, URL-safe, data-URI and per-format detections;
- non-detection of long URLs, paths and prose;
- a split payload used as a field name;
- a CLI producing-path refusal of a prefixed PNG in repeated footer
  furniture.

In `tests/test_strict_audit_boundary.py`, the `late_payload` case puts
the prefixed PNG in a schema-valid `stderr` field and asserts that the
media guard refuses it, so the inventory pin alone cannot satisfy the
case. The previous unknown-field case is renamed `late_unknown_field`.
Test PNGs are deterministic.

Mutation results:

- decoding at offset 0 only: 11 encoded-media tests and both
  `late_payload` cases fail;
- no rejoin pass and no data-URI lookback: 8 tests fail;
- unbounded lookback: 1 test fails;
- a 2-character split limit: 2 tests fail;
- the loose `data\s*:` header rule: 1 test fails.

SABRE round 1 asked for changes on six points: the split bypass,
`data:` parameters, the JPEG fill byte, this section's placement, test
PNG determinism and the false-positive wording. All six are fixed.
Round 2 approved with nits: the unbounded lookback (fixed) and 3-character
CRLF folding (now covered). The guard moved to
`output_qa/strict_media.py` so `strict_sidecars.py` stays below the
soft size limit. The full package suite passed 835 locally.

```bash
PYTHONPATH="$PWD/src" python -m pytest -q \
  tests/test_strict_encoded_media.py tests/test_strict_audit_boundary.py
```

Recommended next milestone: independent review of the scoped paint
and mapping checks, then qualify larger independently annotated
expressions and a portable enforced resource ceiling. Keep output
withheld. No table branch integration or held-out trial.
