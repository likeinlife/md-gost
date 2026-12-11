"""Unit designations the DSTU prose checks recognize without guesswork."""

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
UNITS = tuple(sorted(_UNITS, key=len, reverse=True))
UNIT_RE = "|".join(UNITS)
