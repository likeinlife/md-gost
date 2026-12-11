"""Shared typography and page constants for reference.docx generation."""

from typing import Any

Style = Any

Element = Any

FONT = "Times New Roman"

BODY_FONT_SIZE = 14

CAPTION_FONT_SIZE = 12

NOTE_FONT_SIZE = 12

HEADING_FONT_SIZE = 16

BODY_LINE_SPACING = 1.5

NOTE_LINE_SPACING = 1.0

FIRST_LINE_INDENT_CM = 1.25

# 1,3 пт разрядки вводного слова «Примечание» / «Примечания» (§ 5.1).
NOTE_LABEL_SPACING_TWIPS = "26"

A4_WIDTH_MM = 210

A4_HEIGHT_MM = 297

LEFT_MARGIN_MM = 30

RIGHT_MARGIN_MM = 10

VERTICAL_MARGIN_MM = 20

HEADING_SPACE_BEFORE_PT = 12

DSTU_HEADING_LINE_SPACING = 1.0

DSTU_HEADING_SPACE_PT = BODY_FONT_SIZE * BODY_LINE_SPACING * 2

TOC_NUMBER_CM = 0.75

TOC_LEVEL_STEP_CM = 0.5

TOC_ENTRY_LEVELS = 3

TOC_ENTRY_SPACING = 1.0

CODE_FONT = "Courier New"

CODE_SIZE = 12

THEME_PART = "word/theme/theme1.xml"
