"""Number formatting for display in the interface (file size, duration).

A separate module because these functions are also used in the "History" and "Statistics" tabs.
"""

from __future__ import annotations

_UNITS = ("B", "KiB", "MiB", "GiB")


def format_size(size_bytes: int) -> str:
    """1536 → "1.50 KiB". Binary units (1 KiB = 1024 B), like the 350 MiB limit."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    value = float(size_bytes)
    unit_index = 0
    while value >= 1024 and unit_index < len(_UNITS) - 1:
        value /= 1024
        unit_index += 1
    return f"{value:.2f} {_UNITS[unit_index]}"


def format_duration(seconds: float) -> str:
    """0.4321 → "0.43 s"; 75.5 → "1 min 15.5 s"."""
    if seconds < 60:
        return f"{seconds:.2f} s"
    minutes, rest = divmod(seconds, 60)
    return f"{int(minutes)} min {rest:.1f} s"
