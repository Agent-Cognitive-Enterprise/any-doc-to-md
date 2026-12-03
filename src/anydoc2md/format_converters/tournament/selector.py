"""
Tournament selector — pick the best converter output from a completed tournament.

Flow:
    1. Run hard gates on every adapter's staging dir → disqualify failures.
    2. Score the surviving outputs with build_scorecard (lower = better).
    3. Rank by score; detect near-ties between winner and runner-up.
    4. Return a SelectionResult describing the winner and full ranking.

This module contains pure selection logic (select_from_results) for easy testing,
plus an integration entry-point (select_winner) that wires the full pipeline.

Usage:
    from anydoc2md.format_converters.tournament.selector import select_candidate

    result = select_candidate(source_path, staging_root, adapter_names=["inhouse", "docling"])
    if result.winner:
        print(result.winner, result.winner_score)
    else:
        print("All adapters disqualified")
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from anydoc2md.extraction import DEFAULT_EXTRACTION, ExtractionOptions
from anydoc2md.output_qa.hard_gates import (
    HardGateResult,
    disqualified as gates_disqualified,
    first_failure,
    run_hard_gates,
)
from anydoc2md.output_qa.runner import run_all
from anydoc2md.output_qa.scoring import (
    ScoreCard,
    build_scorecard,
    rank_adapters,
)

# Adapters whose runner-up score is within this many points of the winner
# are flagged as a near-tie for human review (or LLM judging).
NEAR_TIE_THRESHOLD: float = 10.0


# ---------------------------------------------------------------------------
# Result type
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SelectionResult:
    """Outcome of running the selector over a set of adapter results."""

    winner: str | None                          # adapter name, or None if all disqualified
    winner_score: float                         # 0.0 when winner is None
    ranked: list[ScoreCard]                     # eligible adapters, best-first
    disqualified: dict[str, str]                # adapter → first gate failure reason
    near_tie: bool                              # runner-up within NEAR_TIE_THRESHOLD
    near_tie_adapters: list[str] = field(default_factory=list)  # names within threshold

    @property
    def all_disqualified(self) -> bool:
        return self.winner is None

    def to_dict(self) -> dict:
        return {
            "winner": self.winner,
            "winner_score": self.winner_score,
            "near_tie": self.near_tie,
            "near_tie_adapters": self.near_tie_adapters,
            "ranked": [c.to_dict() for c in self.ranked],
            "disqualified": self.disqualified,
        }

    @property
    def candidate(self) -> str | None:
        """Preferred name for the score-selected adapter before later audit."""
        return self.winner


# ---------------------------------------------------------------------------
# Pure selection logic
# ---------------------------------------------------------------------------

def select_from_results(
    scorecards: list[ScoreCard],
    gate_results: dict[str, list[HardGateResult]],
    *,
    near_tie_threshold: float = NEAR_TIE_THRESHOLD,
) -> SelectionResult:
    """
    Select the best adapter from pre-computed scorecards and gate results.

    Args:
        scorecards:         One ScoreCard per adapter (only for gate-passing ones).
        gate_results:       {adapter_name: [HardGateResult]} for ALL adapters,
                            including those that were disqualified.
        near_tie_threshold: Score delta within which runner-up is flagged as near-tie.

    Returns:
        SelectionResult with winner, ranking, and near-tie info.
    """
    disq: dict[str, str] = {}
    for name, gates in gate_results.items():
        if gates_disqualified(gates):
            failure = first_failure(gates)
            disq[name] = failure.reason if failure else "Unknown gate failure"

    ranked = rank_adapters(scorecards)

    if not ranked:
        return SelectionResult(
            winner=None,
            winner_score=0.0,
            ranked=[],
            disqualified=disq,
            near_tie=False,
            near_tie_adapters=[],
        )

    winner_card = ranked[0]
    near_tie_adapters: list[str] = []
    near_tie = False

    if len(ranked) >= 2:
        for runner_up in ranked[1:]:
            delta = runner_up.total_score - winner_card.total_score
            if delta <= near_tie_threshold:
                near_tie = True
                near_tie_adapters.append(runner_up.adapter_name)
            else:
                break  # ranked in order — no need to continue once delta exceeds threshold

    return SelectionResult(
        winner=winner_card.adapter_name,
        winner_score=winner_card.total_score,
        ranked=ranked,
        disqualified=disq,
        near_tie=near_tie,
        near_tie_adapters=near_tie_adapters,
    )


# ---------------------------------------------------------------------------
# Integration entry-point
# ---------------------------------------------------------------------------

def select_candidate(
    source_path: Path,
    staging_root: Path,
    adapter_names: list[str],
    *,
    near_tie_threshold: float = NEAR_TIE_THRESHOLD,
    options: ExtractionOptions = DEFAULT_EXTRACTION,
) -> SelectionResult:
    """
    Run gates + scoring against all adapter staging dirs and select a candidate.

    Each adapter's staging dir is expected at staging_root/{adapter_name}/.
    Adapters whose staging dir has no index.md are automatically disqualified
    by the index_md_exists gate.

    Selection is primarily driven by on-disk artifacts. When a runner-written
    adapter_result.json is present, its non-ok status is authoritative and
    disqualifies the adapter before any Markdown is scored. This prevents a
    timed-out adapter's late index.md write from being selected by direct callers.

    Args:
        source_path:        Original source document (for Layer 2 checks).
        staging_root:       Parent dir containing per-adapter staging dirs.
        adapter_names:      Names of adapters to evaluate.
        near_tie_threshold: Score delta for near-tie detection.

    Returns:
        SelectionResult. Never raises; errors in individual adapters produce
        disqualified entries.
    """
    gate_results: dict[str, list[HardGateResult]] = {}
    scorecards: list[ScoreCard] = []

    for name in adapter_names:
        staging_dir = staging_root / name
        status_gate = _adapter_run_status_gate(staging_dir)
        if status_gate is not None:
            gate_results[name] = [status_gate]
            continue

        gates = run_hard_gates(staging_dir, source_path, omit_images=options.omit_images)
        gate_results[name] = gates

        if options.scientific:
            gates.append(_scientific_gate(staging_dir, options))
        if gates_disqualified(gates):
            continue

        try:
            fixed_md = staging_dir / "index_fixed.md"
            md_file = fixed_md if fixed_md.exists() else None
            report = run_all(staging_dir, source_path, md_file=md_file, options=options)
            card = build_scorecard(report, name)
            scorecards.append(card)
        except Exception as exc:
            # Treat QA runner exceptions as a disqualifying error
            gate_results[name] = gates + [
                HardGateResult(
                    gate_name="qa_runner",
                    passed=False,
                    reason=f"QA runner failed: {exc}",
                )
            ]

    return select_from_results(
        scorecards, gate_results, near_tie_threshold=near_tie_threshold,
    )


def _scientific_gate(directory: Path, options: ExtractionOptions) -> HardGateResult:
    from anydoc2md.format_converters._pdf_scientific import QUALITY_CONTRACT, QUALITY_FILE
    from anydoc2md.format_converters._pdf_scientific_geometry import file_sha256
    from anydoc2md.output_qa.scientific_discovery_receipt import DISCOVERY_QUALITY_CONTRACT

    reason = "Scientific quality receipt missing, invalid or no longer matches output"
    expected_contract = DISCOVERY_QUALITY_CONTRACT if options.discover_math else QUALITY_CONTRACT
    try:
        data = json.loads((directory / QUALITY_FILE).read_text(encoding="utf-8"))
        if (data.get("contract") == expected_contract
                and data.get("diagnostic_markdown_sha256") == file_sha256(directory / "index.md")):
            reason = ("Scientific reference mismatch (FAIL)" if data.get("scientific_fidelity") == "FAIL"
                      else "Scientific fidelity unresolved (NOT VERIFIED)")
    except (OSError, ValueError, AttributeError):
        pass
    # Initial references verify individual witnesses, not whole-document coverage.
    return HardGateResult("scientific_eligibility", False, reason)


def _adapter_run_status_gate(staging_dir: Path) -> HardGateResult | None:
    """Disqualify staging dirs whose runner sidecar records a non-success run.

    Missing or malformed sidecars preserve the older staging-only selector
    behavior. A well-formed non-ok sidecar is trusted over any late Markdown file
    in the same directory.
    """
    sidecar = staging_dir / "adapter_result.json"
    if not sidecar.is_file():
        return None
    try:
        payload = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None

    status = payload.get("status")
    if status == "ok":
        return None
    if not isinstance(status, str) or not status:
        return None

    message = payload.get("error_message")
    if not isinstance(message, str) or not message:
        message = payload.get("stderr")
    if not isinstance(message, str):
        message = ""
    reason = f"Adapter run status is {status!r}."
    if message:
        reason = f"{reason} {message[:300]}"
    return HardGateResult(
        gate_name="adapter_run_status",
        passed=False,
        reason=reason,
    )


def select_winner(
    source_path: Path,
    staging_root: Path,
    adapter_names: list[str],
    *,
    near_tie_threshold: float = NEAR_TIE_THRESHOLD,
) -> SelectionResult:
    """Backward-compatible alias for older callers."""
    return select_candidate(
        source_path,
        staging_root,
        adapter_names,
        near_tie_threshold=near_tie_threshold,
    )
