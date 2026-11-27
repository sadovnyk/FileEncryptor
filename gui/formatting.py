"""Форматування чисел для показу в інтерфейсі (розмір файлу, тривалість).

Окремий модуль, бо ці функції знадобляться також у вкладках «Історія» та «Статистика».
"""

from __future__ import annotations

_UNITS = ("Б", "КіБ", "МіБ", "ГіБ")


def format_size(size_bytes: int) -> str:
    """1536 → «1.50 КіБ». Двійкові одиниці (1 КіБ = 1024 Б), як і ліміт 350 МіБ."""
    if size_bytes < 1024:
        return f"{size_bytes} Б"
    value = float(size_bytes)
    unit_index = 0
    while value >= 1024 and unit_index < len(_UNITS) - 1:
        value /= 1024
        unit_index += 1
    return f"{value:.2f} {_UNITS[unit_index]}"


def format_duration(seconds: float) -> str:
    """0.4321 → «0.43 с»; 75.5 → «1 хв 15.5 с»."""
    if seconds < 60:
        return f"{seconds:.2f} с"
    minutes, rest = divmod(seconds, 60)
    return f"{int(minutes)} хв {rest:.1f} с"
