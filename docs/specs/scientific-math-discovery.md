# Native mathematical-region discovery

`--scientific --no-images --discover-math` (Python:
`ExtractionOptions("omit_strict", "scientific", discover_math=True)`)
is an opt-in native PDF diagnostic. A reference or witnessed
reconstruction request is invalid in this mode. The separate existing
seven-witness qualification remains mandatory. Discovery does not use
those witness coordinates or structural annotations.

## Proposal rules

Group native positioned glyphs by PDF line, break at prose words,
punctuation and large gaps, and use math-font names, local glyph
heights and baselines as supporting evidence. Operators, mathematical
symbols, attached smaller raised digits and compact grouped algebra
can seed candidates. Bare numbering and isolated variables do not.
Font names are hints, not proof of notation, and repeated glyphs
or unclear visibility are not a license to reconstruct.
Compact identifiers, chemical formulae and ranges such as `H2O`,
`B12`, `R540` and `3-5` can seed proposals even in ordinary fonts.

Combine only local pieces supported by explicit geometry: matched
fence edges, an eligible painted rule with text above and below,
a native radical's eligible vinculum, adjacent explicit operators,
an aligned continuation, or a detached, locally aligned condition.
Touching close/open fences can join despite staggered PDF baselines
when their bounds overlap and the rightmost letter of the left piece
and leftmost letter of the right piece agree in baseline. These
letters need not touch the fences, and their agreement is a grouping
hint, not general row ownership.
A visible leading therefore sign may be retained on a supported
single-baseline relation; it cannot be inferred from nearby prose.
Consider rules contained under a radical before the vinculum when
forming groups; preserve the original paint sequence for visibility.
Dependency counting takes quadratic time and linear auxiliary space
in the number of eligible rules, bounded by the drawing cap.
Use the existing scientific grid evidence to suppress table-cell
proposals. Diagram labels do not independently seed formulas; a
math-like region crossing unsupported graphical paint abstains.
Original table, graphical, and text risk records still appear even
when no math proposal is made.

The detector's em thresholds are conservative development heuristics,
not general mathematical typesetting rules. Adjacent same-level runs
break at gaps above 0.72 em or a baseline change above 0.25 em unless
there is specific raised or fence geometry. Stack candidates require
upper and lower text within 0.95 em of a rule. Other join conditions are
bounded in the implementation. Discovery uses the existing scientific
worker limits and caps a page at 768 runs and drawing records each, and
a proposal at 256 mapped glyphs. Exceeding a page cap fails diagnostics.
An oversized proposal retains its full bounds and glyph count, with
`proposal_glyph_limit`, no partial glyph mapping, and no parse.

## Receipt and limits

Opt-in `scientific-quality-6` rows named `pN/mathM` include
`proposal` with layout hint (`inline` or `display`), sorted source
UTF-8 glyph byte ranges, corresponding glyph boxes (`glyph_bounds_cpt`),
the proposal box (`box_cpt`), glyph count, owned rule IDs and
`parse_status`:
`parsed_unverified` with diagnostic LaTeX, or `abstained` with null
expression. Every proposal remains `NOT VERIFIED`. The existing
composition parser runs on discovered glyphs without inventing a
witness; unsupported structure, overlapping competing proposals,
interleaved glyphs and uncertain paint can all cause abstention.
Receipt validation checks closed fields, non-overlapping range ownership,
containment of the claimed glyph boxes and eligible horizontal rule records.

### Fixed-point boxes

`box_cpt` and `glyph_bounds_cpt` are integer centipoints (0.01 pt) in PDF
page coordinates, `[x0, y0, x1, y1]`. Lower edges use the exact floor and
upper edges the exact ceiling of `coordinate * 100`, computed from the
float's integer ratio rather than binary multiplication, so each stored
box contains its source box and is at most 0.01 pt wider on any edge.
Negative coordinates round outward in the same way. Detection, grouping
and parsing use full-precision geometry. The producer rejects malformed
mapped page geometry and checks containment of every claimed glyph and
bar in points before quantisation, so rounding cannot hide a protrusion.
Any malformed mapped geometry, including an ordinary prose glyph on
one page, fails the document-level discovery run. It does not silently
drop the glyph or publish claims from the other pages as a complete
receipt. Quantisation happens only when the row is built. The row's generic `bbox`
stays in full-precision points, like every other region row, and
`box_cpt` must equal its outward quantisation exactly. Every glyph box must
lie inside `box_cpt`, checked with integer comparisons; equal edges are
contained. Coordinates must be integers (not floats or booleans) with
magnitude at most 10^9 centipoints.
CLI readback checks source digest and staged byte slices. Neither verifies
that the worker's geometry claims match the original PDF or that a detected
region is a formula. Discovery readers for 0.12.x require v6; older
discovery receipts must be read with the corresponding older code or
regenerated. Ordinary scientific receipts remain v3.
V6 retains v5's dual box layout and versions the extended LaTeX grammar:
one optional leading `\therefore` on a top-level relation, with no
side condition. Relations nested inside operands do not count.
This is a receipt syntax check, not proof of the source mark or relation.

`receipt_math_emitted` continues to mean *independently witnessed*
reconstruction. Discovery LaTeX is separate. No source formula text
is substituted into the staged Markdown, no winner is published,
and no consumer eligibility is assigned. No OCR or rasterization is
used for detection. Automatic function/operator interpretation,
general table content, diagram-dependent exercises and unrestricted
multiline algebra remain outside the supported scope.
Discovery makes all pages eligible for outline analysis, not just pages
named in references. Comparisons on the retained eight-page development
input do not characterize that cost on larger or denser real documents.

The scientific worker enforces the page limit (256 by default) and the
total receipt limit (8 MiB by default) independently. Discovery's glyph
boxes and ranges consume receipt space, so the byte limit can be reached
with fewer than 256 pages. An exhausted byte or scratch budget reports
`resource_exceeded` and publishes no partial receipt or qualified output.

All byte counts below are the region stream the 8 MiB cap applies to
(the worker's compact JSON rows; the receipt file adds about 2-21 KB of
other fields). Defaults: three interleaved runs pinned to one CPU, median
wall time and largest-process RSS. "Uncapped" runs raised only the
receipt and scratch limits, once, for measurement.

| Input (256 pages unless noted) | v4 discovery | v5 discovery | plain v3 |
| --- | --- | --- | --- |
| 8-page development sample | 267,788 B; 1.69 s; 94 MB | 193,297 B; 1.69 s; 94 MB | 76,636 B; 1.44 s; 93 MB |
| 32 copies of that sample | `resource_exceeded`; uncapped 8,824,205 B, 28.1 s, 245 MB | 6,440,493 B; 28.1 s; 245 MB | 2,509,140 B; 19.3 s; 215 MB |
| Synthetic page of 36 formula lines | `resource_exceeded`; uncapped 28,444,235 B, 36.2 s, 316 MB | `resource_exceeded`; uncapped 18,595,659 B, 35.5 s, 292 MB | 1,902,935 B; 13.1 s; 121 MB |

Integer boxes cut glyph-box bytes by 65-66% and region bytes by 27-35%.
Quantisation costs about 3 microseconds per box. The synthetic page is
a stress input, not a typical document: at its density v5 fits roughly
115 pages. Raising headroom beyond this needs bounded page-level receipt
partitioning, which is not implemented.
TODO (deferred until discovery accuracy improves): investigate page-level
partitioning for dense documents. Preserve explicit aggregate resource
limits and atomic publication. The existing dual boxes and caps stay.

## Evaluation

Grade a completed no-reference receipt against a separately loaded,
sealed development rubric. A match is one-to-one at IoU >= 0.5;
report matched IoU, tight matches (>= 0.8), and incidence-based split
and merge counts separately. Exact reconstruction compares canonical
LaTeX modulo whitespace and enclosing math delimiters, not symbolic
equivalence. Report exact counts both among matched parsed regions
and across all targets, plus proposal abstention and unknown/missed
targets. Region scores on graded windows are not whole-document
coverage. The author of the detector also authored the rubric; no second
annotator reviewed it. It was frozen before the first scored run, then
used in two tuning passes: initial discovery and December 3 Slice 3.
The second pass raised exact Siyavula matches from 17/35 to 21/35
in-sample but produced no gain on the scoped OpenStax or BIPM controls.
This is not evidence of held-out generalization. See December 3 Slice 3
for the outside-window audit and the additional development pages. In
the two OpenStax extracts, the 14 annotated expressions had vector
paint but no native glyphs within their boxes, so neither version
discovered them. This is a detection coverage limit, not a parse
abstention. No vector-outline recognition or OCR was added.
The supplementary BIPM native-font control distinguishes a separate
limit: decimal quantities, units and signed multi-digit powers can split,
including erroneous standalone parses of exponent fragments.
