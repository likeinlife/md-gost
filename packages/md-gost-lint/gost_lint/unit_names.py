"""Unit designations the DSTU prose checks recognize without guesswork."""

import re

NBSP = "\u00a0"
NUMBER = r"(?:[+\-]?\d+(?:[.,]\d+)?)"
_UNITS = (
    "км/ч",
    "м/с",
    "мм²",
    "см²",
    "м²",
    "м³",
    "мм³",
    "см³",
    "кПа",
    "МПа",
    "кВт",
    "МВт",
    "кГц",
    "МГц",
    "мм",
    "см",
    "дм",
    "км",
    "мкм",
    "нм",
    "кг",
    "мг",
    "мс",
    "мин",
    "мл",
    "Гц",
    "Па",
    "Вт",
    "дБ",
)
# Latin counterparts of ``_UNITS`` for mixed-system detection (no bare «м» / «m»).
_LATIN_UNITS = (
    "km/h",
    "m/s",
    "mm²",
    "cm²",
    "m²",
    "m³",
    "mm³",
    "cm³",
    "kPa",
    "MPa",
    "kW",
    "MW",
    "kHz",
    "MHz",
    "mm",
    "cm",
    "dm",
    "km",
    "µm",
    "um",
    "nm",
    "kg",
    "mg",
    "ms",
    "min",
    "ml",
    "Hz",
    "Pa",
    "W",
    "dB",
)
UNITS = tuple(sorted(_UNITS, key=len, reverse=True))
LATIN_UNITS = tuple(sorted(_LATIN_UNITS, key=len, reverse=True))
UNIT_RE = "|".join(UNITS)
LATIN_UNIT_RE = "|".join(re.escape(name) for name in LATIN_UNITS)
