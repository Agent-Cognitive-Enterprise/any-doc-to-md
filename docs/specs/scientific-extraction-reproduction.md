# Scientific extraction: reviewer reproduction

This reproduces the historical investigation, not the current remediation.
For the approved baseline and working implementation use the
[Slices 1–3 replay](scientific-remediation-slices-1-3.md). See the
[implementation proposal and current scorecard](scientific-extraction-integrity.md).
For exact baseline replay, use the measured standalone table worktree or
rebuild that source in scratch as described below. PRAI's submodule does
not include the table branch and must not be expected to match its digests.
Keep outputs, source copies, and renders outside Git. No source-site
download or MinIO write is needed.

## Evidence Identity

| Archive under `~/prai-research-archive/` | Contents |
| --- | --- |
| `adtm-scientific-investigation-20261129/` | Original PDF, cover, eight-page subset, rendered source references, historical commit proxy and main, untouched table patch, raw candidates, promoted Markdown, JSON results, geometry and negative controls. Detached SHA-256 of `run-manifest.json`: `ce08a5af602ac25dab29bcdcece9a3cfdca483094162098071f69fb451d40807`. All 453 entries rehashed on this review. |
| `adtm-scientific-plan-review-20261129.2tALYP/` | Fresh native auto/off, offline Docling tournament and MarkItDown, syscall trace on native, per-run resources and p40 geometry/QA probe. Detached digest in `HANDOFF.md` and the daily progress file. |

The original is 535 pages, 7,089,873 bytes, SHA-256
`c85561eca415a2c4288388f313e0a62a5a25fc8a21c12b7351e13866cfe4453c`.
The eight-page transform is described by `sample-plan.json`: index
order 39, 40, 41, 42, 43, 44, 121, 158 (1-based original PDF pages),
made with PyMuPDF page insertion, not rasterisation. Replay against the
retained subset SHA-256
`6bdab4c0a7a205b72086fb7831d7ce7b5fa16a1b14797f3fcc4f282772bd10f5`
so serialisation changes do not change test inputs. Read-only reference
images are named by original page. Git pins and the dirty patch are
specified in the plan; the `src/` and `tests/` portion of
`git diff` matched the same sections of the sealed patch, SHA-256
`390fb8a9714c68afef3ea9f497d3e2a85072578777ff24f8e45cdd8a8ab0306d`.

The local RL delivery registry (`docs/exports/ludus-export-registry.jsonl`,
matching the original SHA-256 and `status: delivered`) records the
historical `document.md` digest
`b0734d2f6d852466d94d9e99b8098ceb382f007921237ef7a44289ae475b1e73`
and delivery `manifest.json` digest
`3f42c994293a48f1126637eedaf70968a7e35d8de9ced252cfa3c6c5ff95dd20`.
At the investigation cut these were registry pins only. The independent
review recovered both delivered files; Slice C rehashed that recovered
copy on this host. `document.md` is 647,761 bytes and `manifest.json` is
3,148 bytes. Both digests match. The exact historical worker source
tree and original conversion reproducibility remain unverified. Do not
substitute a subset replay for either original delivery or worker source.
See [Slice C evidence](scientific-adversarial-remediation.md).

## Replay The Pipeline

Run on Linux, using already installed tools. The command below assumes
`PWD` is the measured source tree and `.venv/bin/python` is the offline
ADTM environment. To rebuild the measured source without changing any
checkout, use the standalone repository to archive `903898c` into a fresh
scratch directory, then apply only `src/**` from the sealed
`initial-table-worktree.patch` with `git apply --include='src/**'`.
Run from that scratch tree, substituting the absolute interpreter path.

Pin the interpreter and adapter binaries to the local environments below
or supply equivalent offline environments. Do not install missing
specialist models just to repeat this plan.

```bash
set -euo pipefail
base="$HOME/prai-research-archive/adtm-scientific-investigation-20261129"
out=$(mktemp -d)
export PYTHONPATH="$PWD/src" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PATH="$HOME/PycharmProjects/prai-reading-list/.local/ludus/venv-docling/bin:$HOME/PycharmProjects/prai/backend/.venv/bin:$PATH"
pdf="$base/siyavula-scientific-sample.pdf"
printf '%s  %s\n' 6bdab4c0a7a205b72086fb7831d7ce7b5fa16a1b14797f3fcc4f282772bd10f5 "$pdf" | sha256sum -c
run() {
    label=$1; shift
    /usr/bin/time -v -o "$out/$label.time" unshare -Urn .venv/bin/python \
        -m anydoc2md convert "$pdf" --audit-mode light --output-dir "$out/$label" \
        --json "$@" > "$out/$label.json" 2> "$out/$label.stderr"
}
run native-auto --adapter inhouse
run native-off --adapter inhouse --paragraph-repair off
cmp "$out/native-auto/index.md" "$out/native-off/index.md"
cmp "$out/native-auto/index.md" "$base/current-inhouse/index.md"
run docling-pair --adapter inhouse --adapter docling
run markitdown --adapter markitdown
printf 'Replay artifacts: %s\n' "$out"
```

Each run retains adapter `.any-doc-to-md/staging/<name>/index.md` and
`adapter_result.json`, selection JSON, the winner candidate, and final
`index.md`. Inspect `index_fixed.md` only when present: native did not
produce an accepted fixed file on this sample. Compare raw candidate,
chosen candidate and output bytes rather than JSON timing/path fields.
The native digest was `6e854f9653e390d9e68540db15a07bf54cbc8e9572fc278d312f58ddb4212dcb`.
Repeat historical/main by pointing `PYTHONPATH` to the corresponding
`historical-src/src` or `main-src/src` in the first archive and using
distinct output directories. The historical tree is a clean commit proxy,
not a reconstruction of the unknown worker changes.

To inspect the earliest losses, use PyMuPDF `rawdict` with
`TEXTFLAGS_RAWDICT & ~TEXT_PRESERVE_IMAGES`, and `get_drawings()` for
source pages 40 and 42 (subset indices 1 and 3). The p40 probe records
four radical glyphs and four nearby horizontal line segments; see
`p40-root-and-qa.json` and visually check boundary attachment before using
any of those segments as evidence. On p42 compare
`_extract_page_text_blocks` using `page.get_text("dict")`, source block
coordinates and `min_text_len=10` versus `1`. The separate short terms
reappear at 1, but grouping does not. This diagnoses the loss; it is not a
proposed global threshold change.

To reproduce the scientific QA escape without changing any artifacts:

```bash
.venv/bin/python - "$base" <<'PY'
from pathlib import Path
import sys
from anydoc2md.output_qa.hard_gates import gate_text_coverage_minimum

base = Path(sys.argv[1])
source = base / "siyavula-scientific-sample.pdf"
raw = (base / "main-inhouse/.any-doc-to-md/staging/inhouse/index.md").read_text(encoding="utf-8")
print("baseline passed:", gate_text_coverage_minimum(raw, source).passed)
for token, replacement in [("\u2264", "\u2265"), ("\u2212", ""), ("\u00d7", "")]:
    assert token in raw
    result = gate_text_coverage_minimum(raw.replace(token, replacement), source)
    print(ascii(token), raw.count(token), result.passed)
PY
```

Expected: the baseline passes; flipped inequalities (2 tokens), dropped
minus signs (133) and dropped multiplication signs (3) all pass. Denominator
is three mutant outputs, not 138 independent test cases or a false-positive
estimate. The original is not a known-good fidelity control; future checks
need a separate source-verified positive for each corruption.

## Source-First Witnesses

These expectations were transcribed from rendered originals, not pulled
from a candidate. Each row is one inspected region, not an assertion
about all equations or all cells on the page.

| Region | What the source requires | Inhouse / Docling / MarkItDown observations |
| --- | --- | --- |
| p40, Worked Example 16 Step 2 and Example 17 Step 1 | Four cube roots; index 3, overbar scope and raised powers attached to their own operands. In Example 16 the two radicands are `y^3` and `27`. | Native splits radicals into separate text lines; Docling retains linear `3√y3` but no distinct index/power representation; MarkItDown drops root symbols in the corresponding prose. |
| p41, Worked Example 17 Step 2 | Final factor includes `4t^2 - 10tp + 25p^2`, with raised powers on the first and last terms. | Native joins spans with spaces. Docling's display content includes a formula-not-decoded placeholder. MarkItDown linearises the powers and inserts a CID placeholder in place of the minus. |
| p42, after the explanatory lead-in | Stacked `x^2 + 3x` over `x + 3`, with one fraction bar. Do not associate a nearby line with the wrong numerator. | Native omits that standalone fraction; Docling leaves a formula placeholder; MarkItDown gives separate numerator/denominator lines, with no fraction relation. |
| p121, triangle illustration | Label locations, line geometry and right-angle relation are part of the source. | Retain text, but do not certify the exercise or infer a missing diagram from prose alone. No visual reconstruction assessed. |
| p158, set and interval notation grids | Two headerless grids, each 3 rows by 2 columns. The examples labels precede and are outside the grids. Interval signs and boundary bracket styles are semantic. | Native table branch invents headers; clean main emits no grid. Docling promotes the first data row to header; MarkItDown also produces spurious table-like structure elsewhere. No 12-cell fidelity percentage claimed. |

## Measurements And Dependencies

Eight input pages per run; pages/s is eight divided by wall time, not a
whole-corpus estimate. CPU is user plus kernel time. RSS is the
`time -v` high-water for the process/children; not aggregate worker RSS.
Retained workspace is the fresh output tree's apparent byte size,
including duplicate staging/promotion artifacts, not peak temporary disk.

| Fresh run | Wall / pages/s | CPU s | RSS KiB | Retained bytes / exported image bytes |
| --- | --- | --- | --- | --- |
| Native, network-syscall trace | 2.34 s / 3.42 | 2.17 | 91,364 | 39,224 / 0 |
| Native, repair off | 1.90 s / 4.21 | 1.89 | 91,948 | 39,236 / 0 |
| Native + Docling | 31.29 s / 0.26 | 55.05 | 1,787,028 | 67,797 / 11,085 in Docling staging, 0 promoted |
| MarkItDown | 4.34 s / 1.84 | 5.13 | 174,044 | 56,745 / 0 |

Docling itself took 22.508 s in the pair run. All winners had zero audit
requests; the native syscall trace shows an IPv6 loopback bind probe that
failed inside the isolated namespace and no connects. The other runs were
also network-isolated and have empty audit histories. No peak disk, GPU
utilisation, or VRAM measurement was taken. Native promoted Markdown was
12,038 bytes (2.62% of subset PDF bytes); MarkItDown was 17,702 (3.86%).
Treat differences from the first archive as separate executions, not speedups.

Native environment: Python 3.13, PyMuPDF 1.27.2.3, PyYAML 6.0.3, Beautiful
Soup 4.14.3, requests 2.34.2. Docling 2.154.0 / core 2.108.0 / parse 7.28.0,
ONNX Runtime 1.32.0, PyTorch 2.15.0+cpu, cached layout snapshot
`8f39ad3c0b4c58e9c2d2c84a38465abf757272d8` and model bundle snapshot
`fc0f2d45e2218ea24bce5045f58a389aed16dc23` reported in runtime logs.
These are not fresh weight hashes. No formula enrichment. MarkItDown
0.1.5. Pandoc 3.1.3 present but inapplicable to PDF; Marker and
Unstructured were not available in the measured environments.

## Corpus Reservation

The eight Siyavula development pages and cover are not a holdout. Reserve
the following original PDF windows now; their bytes were hash-checked,
but **the reserved pages were not opened, rendered or converted in this
investigation**. These are deterministic page windows, not claims about
what content they contain. A reviewer must annotate them before viewing
candidate output. Prior TRACE use of the same documents does not supply
ADTM holdout labels.

| Source | Original SHA-256 | Held-out PDF pages (1-based) |
| --- | --- | --- |
| Siyavula Grade 10 Mathematics Learner EN v11 | `c85561eca415a2c4288388f313e0a62a5a25fc8a21c12b7351e13866cfe4453c` | 201-204, 309-312 |
| OpenStax Chemistry: Atoms First 2e, 1,201 pages | `083f28d4574dc50a927a67efd19e89cfca2284f1f4e63efe2d1c804523288cfb` | 101-104 |
| BIPM SI Brochure 9th ed., v4.01 EN, 102 pages | `5442eea2c680caf77a9d96879205a97f57c7c270b98a0bd0126c18fefe47e02c` | 22-25 |

The last two are retained as `originals/<sha>.pdf` in the local research
source inventory; do not copy or modify the database. Keep these source
bytes external and confirm per-source rights for future processing and
redistributed snippets. This reservation does not qualify physics,
non-English/RtL, scanned or multicolumn PDFs, merged-cell tables, or
authored MathML/LaTeX and native structured sources. Add eligible
development fixtures and a separately reserved window per missing
stratum before making those claims, even if the current reserve passes.

## Undelivered Consumer Requests

The established Codex task list exposed no identifiable RL or Ludus
recipient in this session; no tmux relay was available. The earlier RL
handoff and delivery registry were available read-only. These requests
have not been delivered now:

- **Reading List:** supply the exact delivered `document.md` and manifest
  matching the registry pins above, pre-normalisation/repaired candidate
  Markdown, QA score and refusal reports, worker revision and dirty diff,
  adapter/model versions, CLI config and relevant page/region references.
  Supply a small set of retained physics, chemistry, multilingual,
  tabular, scanned and diagram-dependent problems with provenance and
  rights. Do not redownload the pinned Siyavula PDF.
- **Ludus:** confirm inline/display LaTeX support, treatment of exact
  qualifiers, captions and unresolved assets, how an ineligible region
  or document is refused, expected receipt shape and examples of observed
  corruption. Confirm consumer acknowledgement and retention/cleanup
  boundaries for temporary and consumer-owned outputs. Do not re-enable
  extraction or train on the pilot based on this plan.

No cross-repository edits, delivery changes, training, or release.
