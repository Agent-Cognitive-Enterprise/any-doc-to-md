# Proposed Scientific Recognition Interface

Status: design only. Native PDF witnesses do not use this interface.
No mathematical OCR, rasterization, outline recognition, or implicit
fallback is implemented.

## Evidence boundary

Recognition would accept a single bounded page region, identified by
source SHA-256, one-based physical page, page-space rectangle and paint
sequence range. An explicit input variant would carry either restricted
vector paths with transforms and clip evidence, or an ephemeral
page-render tile with resolution, pixel-to-page transform and render
digest. No source image assets, embedded image streams, or tile data
would be copied to staging by the recognizer. The existing strict
no-images workflow would not invoke either recognizer implicitly.
Any future transient raster rendering would require separate opt-in,
an explicit profile contract and review of its processing boundary.

## Result contract

The proposed interface is
`recognize(region_evidence, recognizer_identity, budget) -> proposals`.
The result is a bounded ordered set of candidate tokens and relation
edges, each with source-local evidence identifiers, approximate page
bounds, and any competing interpretation. A raster evidence ID is
not a native glyph ID; likewise, an outline match is not a Unicode
mapping. Results use `proposed`, `ambiguous`, `unsupported`, or
`resource_exhausted`; no recognizer can emit structural PASS.

A separate verifier would map each proposal to pinned source evidence
and an independently authored reference before accepting diagnostic
LaTeX. It must preserve competing hypotheses and refuse missing,
conflicting, detached or reused ownership. Receipts may store digests,
bounds, adapter and model identities, status and warnings, not raster
payloads. A suitable later acceptance gate would include negative
controls for look-alike symbols, occlusion, overbar scope, clip and
coordinate transforms, and a disjoint retained corpus for evaluation.

Radical outlines have a second prerequisite. A typeset vinculum is
painted after the sign and touches it, so current visibility marks
the sign `uncertain` and the spatial parser refuses it even with an
outline. Any outline producer must pair the outline with join evidence
that the owned vinculum is the only later paint over the sign and
does not hide its ink; see the bounded radical section of
[the remediation spec](scientific-adversarial-remediation.md).

## Resource and publication policy

Cap pixels, path items, token candidates, memory, scratch, CPU and wall
time in a supervised process with no implicit network or model download.
Record implementation and model digests and bounded replay inputs.
No outputs can escape the existing diagnostic publication gate; a
proposal does not change original Markdown, no-images guarantees or
consumer eligibility. Choosing engines, model licences and a future
profile is explicitly deferred.
