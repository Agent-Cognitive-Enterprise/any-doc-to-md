"""Resource policy for opt-in scientific jobs."""

from dataclasses import dataclass, fields


class ResourceExceeded(ValueError):
    pass


@dataclass(frozen=True)
class ScientificBudget:
    source_bytes: int = 64 * 1024**2
    pages: int = 256
    page_items: int = 24_000
    page_geometry_bytes: int = 8 * 1024**2
    receipt_bytes: int = 8 * 1024**2
    scratch_bytes: int = 24 * 1024**2
    worker_memory_bytes: int = 1024**3
    wall_seconds: int = 90

    def __post_init__(self):
        if any(
            type(getattr(self, f.name)) is not int or getattr(self, f.name) <= 0
            for f in fields(self)
        ):
            raise ValueError("Scientific budget limits must be positive integers")
