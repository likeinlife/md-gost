"""List marker and run font formatting."""

import sys
from typing import Any, Final

from docx.document import Document as DocxDocument

from gost_builder.ooxml import WORD_TAG_PREFIX
from gost_builder.postprocess.dashes import EN_DASH
from gost_builder.profile import Profile

FONT = "Times New Roman"

BODY_FONT_SIZE = 14

# Marker sits at the body first-line indent (1.25 cm).
INDENT_TWIPS = 709
# Previous firstLine + default tab left ~one Word tab (720 twips) between the
# marker and the text. Rules only require the 1.25 cm list indent, so use half.
MARKER_GAP_TWIPS = 360

BRACKET_FORMATS: Final = frozenset(
    ("decimal", "lowerLetter", "upperLetter", "russianLower", "russianUpper"),
)


def set_rfonts(rpr: Any) -> Any:
    """Force Times New Roman on a run-properties element."""
    rfonts = rpr.find(f"{WORD_TAG_PREFIX}rFonts")
    if rfonts is None:
        rfonts = rpr.makeelement(f"{WORD_TAG_PREFIX}rFonts", {})
        rpr.insert(0, rfonts)
    for attribute in ("ascii", "hAnsi", "cs"):
        rfonts.set(f"{WORD_TAG_PREFIX}{attribute}", FONT)
    return rfonts


def set_marker_indent(ppr: Any) -> None:
    """Put the marker at 1.25 cm; text starts a half-tab further right.

    Hanging indent keeps wrapped lines under the text, not under the marker.
    """
    text_left = INDENT_TWIPS + MARKER_GAP_TWIPS
    ind = _get_or_create(ppr, "ind")
    ind.set(f"{WORD_TAG_PREFIX}left", str(text_left))
    ind.set(f"{WORD_TAG_PREFIX}hanging", str(MARKER_GAP_TWIPS))
    ind.attrib.pop(f"{WORD_TAG_PREFIX}firstLine", None)
    tabs = _get_or_create(ppr, "tabs")
    for child in list(tabs):
        tabs.remove(child)
    tab = tabs.makeelement(f"{WORD_TAG_PREFIX}tab", {})
    tab.set(f"{WORD_TAG_PREFIX}val", "num")
    tab.set(f"{WORD_TAG_PREFIX}pos", str(text_left))
    tabs.append(tab)


def _update_marker(level: Any, kind: str | None, *, profile: Profile | None) -> None:
    marker_text = None
    if kind == "bullet":
        marker_text = EN_DASH
    elif profile is Profile.DSTU and kind in BRACKET_FORMATS:
        marker_text = "%1)"
    if marker_text is None:
        return
    marker = level.find(f"{WORD_TAG_PREFIX}lvlText")
    if marker is None:
        marker = level.makeelement(f"{WORD_TAG_PREFIX}lvlText", {})
        level.append(marker)
    marker.set(f"{WORD_TAG_PREFIX}val", marker_text)


def _format_numbering_level(level: Any, *, profile: Profile | None) -> None:
    numfmt = level.find(f"{WORD_TAG_PREFIX}numFmt")
    kind = None if numfmt is None else numfmt.get(f"{WORD_TAG_PREFIX}val")
    _update_marker(level, kind, profile=profile)
    run_properties = _get_or_create(level, "rPr")
    set_rfonts(run_properties)
    _set_run_size(level, run_properties)
    set_marker_indent(_get_or_create(level, "pPr"))


def _get_or_create(element: Any, tag: str) -> Any:
    child = element.find(f"{WORD_TAG_PREFIX}{tag}")
    if child is not None:
        return child
    child = element.makeelement(f"{WORD_TAG_PREFIX}{tag}", {})
    element.append(child)
    return child


def _set_run_size(level: Any, run_properties: Any) -> None:
    for tag in ("sz", "szCs"):
        size = level.find(f"{WORD_TAG_PREFIX}rPr/{WORD_TAG_PREFIX}{tag}")
        if size is None:
            size = run_properties.makeelement(f"{WORD_TAG_PREFIX}{tag}", {})
            run_properties.append(size)
        size.set(f"{WORD_TAG_PREFIX}val", "28")


def fix_numbering(doc: DocxDocument, profile: Profile | None = None) -> None:
    """Set list markers and numbering to GOST formatting."""
    try:
        levels = doc.part.numbering_part.element.iter(f"{WORD_TAG_PREFIX}lvl")
    except Exception as error:  # noqa: BLE001 — numbering part may be absent
        sys.stdout.write(f"WARN no numbering part: {error}\n")
        return
    for level in levels:
        _format_numbering_level(level, profile=profile)
