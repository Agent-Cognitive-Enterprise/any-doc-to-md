"""
Tournament orchestrator — full pipeline for one source document.

Wires together:
    classify → run_tournament → select_candidate → post-selection LLM audit → promote_winner

The winner's staging dir is copied to ``staging_root/winner/`` so downstream
code always reads from a stable path regardless of which adapter won.

Usage:
    from anydoc2md.format_converters.tournament.orchestrator import (
        run_full_tournament,
        TournamentResult,
        WINNER_DIR_NAME,
    )

    result = run_full_tournament(source_path, staging_root)
    if result.winner:
        print(f"Winner: {result.winner} → {result.winner_staging_dir}")
    else:
        print("All adapters disqualified — manual review needed")
"""
from __future__ import annotations

import shutil
from dataclasses import dataclass, replace
from pathlib import Path
from tempfile import TemporaryDirectory

from anydoc2md._publish_directory import publish_directory

from anydoc2md.extraction import DEFAULT_EXTRACTION, ExtractionOptions
from anydoc2md.output_qa.strict_images import validate_image_free
from anydoc2md.output_qa.strict_images import inventory
from anydoc2md.fix_application import apply_fix_extensions
from anydoc2md.paragraph_repair.application import apply_paragraph_continuity_repair
from anydoc2md.paragraph_repair.model import ParagraphRepairSettings
from anydoc2md.staging_hygiene import prepare_adapter_fixed_output_slot
from anydoc2md.format_converters.adapters.base import AdapterResult
from anydoc2md.format_converters.classification.classify_document import (
    DocumentTraits,
    classify,
    unassessed_traits,
)
from anydoc2md.format_converters.tournament.runner import (
    default_adapter_names,
    run_tournament,
)
from anydoc2md.format_converters.tournament.audit import (
    CandidateAudit,
    MAX_AUDIT_ATTEMPTS,
    run_post_selection_audit_loop,
)
from anydoc2md.format_converters.tournament.remediation import (
    RemediationPlan,
)
from anydoc2md.format_converters.tournament.selector import (
    NEAR_TIE_THRESHOLD,
    SelectionResult,
    select_candidate,
)
from anydoc2md.llm_judge import JudgeVerdict
from anydoc2md.settings import (
    AUDIT_MODE_AUTO,
    AUDIT_MODE_LIGHT,
    AnyDocToMdConfigError,
    JudgeSettings,
    PARAGRAPH_REPAIR_AUTO,
    PARAGRAPH_REPAIR_OFF,
    load_judge_settings_from_env,
    normalize_audit_mode,
    normalize_paragraph_repair_mode,
)

WINNER_DIR_NAME = "winner"


# ---------------------------------------------------------------------------
# Result type
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TournamentResult:
    """Outcome of the full tournament pipeline for one source document."""

    source_path: Path
    traits: DocumentTraits
    adapter_results: list[AdapterResult]
    selection: SelectionResult
    judge_verdict: JudgeVerdict | None
    remediation_plan: RemediationPlan | None
    audit_history: list[CandidateAudit]
    audit_mode: str
    winner: str | None
    winner_staging_dir: Path | None
    promoted: bool
    escalated: bool = False
    options: ExtractionOptions = DEFAULT_EXTRACTION
    output_validation_error: str | None = None

    def to_dict(self) -> dict:
        return {
            "source_path": str(self.source_path),
            "winner": self.winner,
            "winner_staging_dir": str(self.winner_staging_dir) if self.winner_staging_dir else None,
            "promoted": self.promoted,
            "traits": self.traits.to_dict(),
            "selection": self.selection.to_dict(),
            "judge_verdict": self.judge_verdict.to_dict() if self.judge_verdict else None,
            "remediation_plan": self.remediation_plan.to_dict() if self.remediation_plan else None,
            "audit_history": [audit.to_dict() for audit in self.audit_history],
            "audit_mode": self.audit_mode,
            # Full per-adapter run status (status/error_message/timing/exit_code)
            # for every adapter, including those excluded from selection because
            # they timed out or errored. Selection only ranks run-succeeded
            # adapters, so this is the authoritative record of why an adapter is
            # absent from selection.ranked/disqualified.
            "adapter_results": [r.to_dict() for r in self.adapter_results],
            "adapter_timing_ms": {
                r.method_name: r.timing_ms for r in self.adapter_results
            },
            "escalated": self.escalated,
            **({"extraction_options": self.options.to_dict(),
                "image_fidelity": "NOT APPLICABLE" if self.options.omit_images else "NOT VERIFIED",
                "image_count_basis": "raster_paint_operations" if self.options.omit_images else "legacy",
                "output_validation_error": self.output_validation_error}
               if self.options.isolated else {}),
        }


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def run_full_tournament(
    source_path: Path,
    staging_root: Path,
    adapters: list[str] | None = None,
    *,
    near_tie_threshold: float = NEAR_TIE_THRESHOLD,
    judge_settings: JudgeSettings | None = None,
    audit_mode: str | None = None,
    promote: bool = True,
    timeout_s: int = 600,
    max_audit_attempts: int = MAX_AUDIT_ATTEMPTS,
    paragraph_repair: str | None = None,
    options: ExtractionOptions = DEFAULT_EXTRACTION,
) -> TournamentResult:
    """
    Run the complete converter tournament for one source document.

    Pipeline stages:
      1. classify(source_path)              → DocumentTraits
      2. run_tournament(...)                → list[AdapterResult]
      3. clean/apply repairs and fixes      → index_fixed.md when improved/accepted
      4. select_candidate(...)              → SelectionResult
      5. audit ranked candidates            → final audited winner or escalation
      6. promote_winner(...) if promote     → copy winner dir to staging_root/winner/

    Args:
        source_path:        Source document to convert.
        staging_root:       Root dir; each adapter writes to staging_root/{name}/;
                            winner is promoted to staging_root/winner/.
        adapters:           Adapter names to run (default: inhouse only).
        near_tie_threshold: Score delta retained for backward-compatible ranking metadata.
        judge_settings:     Optional explicit settings for the LLM audit.
        audit_mode:         Defaults to "auto" (light for scientific diagnostics).
                            "auto" uses the judge when configured, otherwise
                            falls back to score-only light mode. "light" skips
                            the LLM audit and accepts the selected candidate.
        promote:            Copy winner staging dir to staging_root/winner/.
        timeout_s:          Per-adapter conversion timeout (seconds).
        max_audit_attempts: Maximum number of ranked candidates to audit before escalation.
        paragraph_repair:   Defaults to "auto" (off for opt-in extraction).
                            "auto" runs deterministic paragraph continuity repair
                            before project-local fix extensions; "off" clears any
                            paragraph-repair artifacts and skips repair promotion.

    Returns:
        TournamentResult.  Never raises — failures are captured in result fields.
    """
    adapter_names = default_adapter_names() if adapters is None else list(adapters)
    options.validate_modes(audit_mode, paragraph_repair)
    default_audit = AUDIT_MODE_LIGHT if options.scientific else AUDIT_MODE_AUTO
    default_repair = PARAGRAPH_REPAIR_OFF if options.isolated else PARAGRAPH_REPAIR_AUTO
    normalized_audit_mode = normalize_audit_mode(
        audit_mode if audit_mode is not None else default_audit,
    )
    normalized_paragraph_repair = normalize_paragraph_repair_mode(
        paragraph_repair if paragraph_repair is not None else default_repair,
    )
    staging_root.mkdir(parents=True, exist_ok=True)

    # Stage 1: classify
    traits = (
        unassessed_traits(source_path) if options.scientific
        else classify(source_path, omit_images=options.omit_images)
    )

    # Stage 2: run all adapters
    adapter_results = run_tournament(
        source_path, staging_root, adapter_names, timeout_s=timeout_s, options=options,
    )
    if options.isolated and adapter_results:
        staging_root = adapter_results[0].staging_dir.parent

    # Only adapters the runner reported as succeeded ("ok") may be repaired,
    # scored, selected, or promoted. A timed-out adapter's worker thread can
    # still be running after run_tournament returns — the wall-clock timeout
    # shuts the pool down with wait=False — and write a late index.md into its
    # staging dir after the runner cleared it. Keying the stages below on the
    # presence of on-disk artifacts instead of the returned status would let
    # that resurrected output be repaired, scored, and published as if it had
    # succeeded. AdapterResult.status is the authoritative signal here, so a
    # timed-out/errored adapter is excluded regardless of what is on disk.
    run_succeeded = {r.method_name for r in adapter_results if r.status == "ok"}
    selectable_names = [name for name in adapter_names if name in run_succeeded]

    # Stage 2.3: clear stale generated fixed-output artifacts before any current-run
    #            fix-extension, selection, or publishing stage inspects the slot, so a
    #            rerun into a reused staging dir cannot select/publish a prior run's
    #            index_fixed.md.
    # Stage 2.4: run built-in paragraph repair after stale-output hygiene and
    #            before project-local fixes. In "off" mode, call the helper with
    #            disabled settings so it clears owned paragraph-repair artifacts
    #            that a prior identical run could otherwise promote.
    # Stage 2.5: apply fix extensions to each adapter's output (in-place),
    #            composing any trusted repair candidate into index_fixed.md.
    disabled_repair_settings = ParagraphRepairSettings(enabled=False)
    for name in ([] if options.isolated else selectable_names):
        adapter_dir = staging_root / name
        if (adapter_dir / "index.md").exists():
            prepare_adapter_fixed_output_slot(adapter_dir)
            if normalized_paragraph_repair == PARAGRAPH_REPAIR_OFF:
                apply_paragraph_continuity_repair(
                    name,
                    adapter_dir,
                    source_path,
                    settings=disabled_repair_settings,
                )
            else:
                apply_paragraph_continuity_repair(name, adapter_dir, source_path)
            apply_fix_extensions(name, adapter_dir, staging_root, source_path)

    # Stage 3: gate + score → select winner (uses index_fixed.md when present).
    # Only run-succeeded adapters are eligible; see the run_succeeded note above.
    selection = select_candidate(source_path, staging_root, selectable_names,
                                 near_tie_threshold=near_tie_threshold, options=options)

    # Stage 4: audit the selected candidate, then retry lower-ranked candidates if needed.
    resolved_judge_settings = _resolve_judge_settings(
        audit_mode=normalized_audit_mode,
        judge_settings=judge_settings,
    )
    validation_error = next(
        (item.error_message for item in adapter_results if item.status == "output_rejected"),
        None,
    )
    pins = {}
    if options.omit_images:
        try:
            pins = {card.adapter_name: inventory(staging_root / card.adapter_name) for card in selection.ranked}
        except (OSError, ValueError):
            validation_error = "Strict candidate inventory changed before audit"
    if validation_error or normalized_audit_mode == AUDIT_MODE_LIGHT or resolved_judge_settings is None:
        audit_result = None
        judge_verdict = None
        remediation_plan = None
        winner = selection.candidate if validation_error is None else None
    else:
        try:
            audit_result = run_post_selection_audit_loop(
                selection=selection,
                adapter_results=adapter_results,
                source_path=source_path,
                traits=traits,
                settings=resolved_judge_settings,
                max_attempts=max_audit_attempts,
                remediation_target_adapter=selection.candidate or "inhouse",
            )
        except (OSError, ValueError, RuntimeError):
            if not options.omit_images:
                raise
            audit_result = None
            validation_error = "Strict candidate audit did not finish"
        judge_verdict = audit_result.final_verdict if audit_result is not None else None
        remediation_plan = audit_result.remediation_plan if audit_result is not None else None
        winner = audit_result.winner if audit_result is not None else None

    # Stage 5: promote winner
    winner_staging_dir: Path | None = None
    promoted = False

    if winner and options.omit_images:
        try:
            winner_staging_dir = _validated_strict_output(staging_root / winner, pins[winner], promote)
            promoted = promote
        except (OSError, ValueError, KeyError) as exc:
            validation_error = (
                str(exc) if isinstance(exc, ValueError)
                else "Strict candidate output changed or failed final validation"
            )
            adapter_results = [
                replace(item, status="output_rejected", error_message=validation_error)
                if item.method_name == winner else item for item in adapter_results
            ]
            winner = None
    elif winner and promote:
        src_dir = staging_root / winner
        dst_dir = staging_root / WINNER_DIR_NAME
        if src_dir.is_dir():
            _promote(src_dir, dst_dir)
            winner_staging_dir = dst_dir
            promoted = True
    elif winner:
        # promote=False: point at the adapter's own dir
        winner_staging_dir = staging_root / winner

    return TournamentResult(
        source_path=source_path,
        traits=traits,
        adapter_results=adapter_results,
        selection=selection,
        judge_verdict=judge_verdict,
        remediation_plan=remediation_plan,
        audit_history=[] if audit_result is None else audit_result.audits,
        audit_mode=normalized_audit_mode if resolved_judge_settings is not None else AUDIT_MODE_LIGHT,
        winner=winner,
        winner_staging_dir=winner_staging_dir,
        promoted=promoted,
        escalated=False if audit_result is None else audit_result.escalated,
        options=options,
        output_validation_error=validation_error,
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _promote(src: Path, dst: Path) -> None:
    """Copy src dir to dst, replacing any existing dst."""
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def _validated_strict_output(src: Path, pin: dict[str, str], promote: bool) -> Path:
    validate_image_free(src)
    if "index.md" not in pin or inventory(src) != pin:
        raise ValueError("Strict output does not match the selected candidate")
    if not promote:
        return src
    dst = src.parent / WINNER_DIR_NAME
    with TemporaryDirectory(prefix="verified-", dir=src.parent) as scratch:
        sealed = Path(scratch) / "candidate"
        shutil.copytree(src, sealed)
        validate_image_free(sealed)
        if inventory(sealed) != pin:
            raise ValueError("Promoted output does not match the selected candidate")
        publish_directory(sealed, dst)
    return dst


def _resolve_judge_settings(
    *,
    audit_mode: str,
    judge_settings: JudgeSettings | None,
) -> JudgeSettings | None:
    if audit_mode == AUDIT_MODE_LIGHT:
        return None
    if judge_settings is not None:
        return judge_settings
    try:
        return load_judge_settings_from_env()
    except AnyDocToMdConfigError:
        return None
