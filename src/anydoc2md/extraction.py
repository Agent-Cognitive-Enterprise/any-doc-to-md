"""Public extraction options and the initially qualified adapter capabilities."""

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

from anydoc2md.settings import AUDIT_MODE_LIGHT, PARAGRAPH_REPAIR_OFF
from anydoc2md.scientific_budget import ScientificBudget


@dataclass(frozen=True)
class ExtractionOptions:
    image_policy: Literal["full_fidelity", "omit_strict"] = "full_fidelity"
    profile: Literal["standard", "scientific"] = "standard"
    reference: Path | None = None
    budget: ScientificBudget = ScientificBudget()
    reconstruct: bool = False
    discover_math: bool = field(default=False, kw_only=True)

    def __post_init__(self) -> None:
        if self.image_policy not in {"full_fidelity", "omit_strict"}:
            raise ValueError("Unknown extraction image policy")
        if self.profile not in {"standard", "scientific"}:
            raise ValueError("Unknown extraction profile")
        if self.scientific and not self.omit_images:
            raise ValueError(
                "Scientific diagnostics require strict image exclusion (--no-images)"
            )
        if self.reference is not None and not self.scientific:
            raise ValueError("Scientific references require the scientific profile")
        if self.reconstruct and (not self.scientific or self.reference is None):
            raise ValueError("Diagnostic reconstruction requires a scientific reference")
        if type(self.discover_math) is not bool:
            raise ValueError("Math discovery must be enabled or disabled")
        if self.discover_math and (not self.scientific or self.reference is not None):
            raise ValueError("Math discovery requires the scientific profile without references")

    @property
    def omit_images(self) -> bool:
        return self.image_policy == "omit_strict"

    @property
    def scientific(self) -> bool:
        return self.profile == "scientific"

    @property
    def isolated(self) -> bool:
        return self.omit_images or self.scientific

    def to_dict(self) -> dict:
        values = asdict(self)
        values["reference"] = self.reference is not None
        if not self.discover_math:
            values.pop("discover_math")
        if not self.scientific:
            values.pop("budget")
            values.pop("reconstruct")
        return values

    def validate_modes(
        self, audit_mode: str | None, paragraph_repair: str | None
    ) -> None:
        if (
            self.scientific
            and audit_mode is not None
            and audit_mode.strip().lower() != AUDIT_MODE_LIGHT
        ):
            raise ValueError("Scientific diagnostics require light audit")
        if (
            self.isolated
            and paragraph_repair is not None
            and paragraph_repair.strip().lower() != PARAGRAPH_REPAIR_OFF
        ):
            raise ValueError("Opt-in extraction requires paragraph repair off")


DEFAULT_EXTRACTION = ExtractionOptions()


def supports_options(
    adapter: str, version: str, source: Path, options: ExtractionOptions
) -> bool:
    return not options.isolated or (
        adapter == "inhouse" and version == "1.0" and source.suffix.lower() == ".pdf"
    )
