"""Constants shared by frame document XML operations."""

from types import MappingProxyType

TWIPS_PER_CM = 567
TWIPS_PER_PT = 20
EMU_PER_TWIP = 635
FRAME_LEFT_MM = 25
FRAME_EDGE_MM = 5
FRAME_EDGE_TWIPS = round(FRAME_EDGE_MM * TWIPS_PER_CM / 10)
FIRST_STAMP_MM = 40
STAMP_CLEARANCE_MM = 5

# Only form 2 needs a taller text exclusion zone. Its empty first-page footer
# starts at the frame edge and reaches above the stamp. Keep the footer offset
# inside the normal bottom margin so continuation pages retain their full height.
FIRST_BOTTOM_MM = FRAME_EDGE_MM + FIRST_STAMP_MM + STAMP_CLEARANCE_MM
FIRST_FOOTER_TWIPS = round(FIRST_BOTTOM_MM * TWIPS_PER_CM / 10) - FRAME_EDGE_TWIPS

PG_SZ = MappingProxyType({"w": "11907", "h": "16840", "code": "9"})
# Text margins inside the frame: left 30 mm (GOST § 5.1), right/top/bottom
# clear the 5 mm frame edge plus room for the form-2a strip at the bottom.
PG_MAR = MappingProxyType(
    {
        "top": "567",
        "right": "709",
        "bottom": "1559",
        "left": "1701",
        "header": "510",
        "footer": str(FRAME_EDGE_TWIPS),
        "gutter": "0",
    },
)

# Frame inset from the physical A4 edge (§ 5.1): 25 mm left, 5 mm elsewhere.
FRAME_LEFT_TWIPS = round(FRAME_LEFT_MM * TWIPS_PER_CM / 10)
FRAME_WIDTH_TWIPS = int(PG_SZ["w"]) - FRAME_LEFT_TWIPS - FRAME_EDGE_TWIPS
FRAME_HEIGHT_TWIPS = int(PG_SZ["h"]) - FRAME_EDGE_TWIPS - FRAME_EDGE_TWIPS

FRAME_LEFT_EMU = FRAME_LEFT_TWIPS * EMU_PER_TWIP
FRAME_TOP_EMU = FRAME_EDGE_TWIPS * EMU_PER_TWIP
FRAME_WIDTH_EMU = FRAME_WIDTH_TWIPS * EMU_PER_TWIP
FRAME_HEIGHT_EMU = FRAME_HEIGHT_TWIPS * EMU_PER_TWIP


def twips_as_pt(twips: int) -> str:
    """Format twips as a CSS point length used in VML style attributes."""
    points = twips / TWIPS_PER_PT
    return f"{points:.2f}".rstrip("0").rstrip(".")


FRAME_STYLE = (
    "position:absolute;"
    f"margin-left:{twips_as_pt(FRAME_LEFT_TWIPS)}pt;"
    f"margin-top:{twips_as_pt(FRAME_EDGE_TWIPS)}pt;"
    f"width:{twips_as_pt(FRAME_WIDTH_TWIPS)}pt;"
    f"height:{twips_as_pt(FRAME_HEIGHT_TWIPS)}pt;"
    "mso-position-horizontal-relative:page;"
    "mso-position-vertical-relative:page"
)

SECTPR_ORDER = (
    "headerReference",
    "footerReference",
    "footnotePr",
    "endnotePr",
    "type",
    "pgSz",
    "pgMar",
    "paperSrc",
    "pgBorders",
    "lnNumType",
    "pgNumType",
    "cols",
    "formProt",
    "vAlign",
    "noEndnote",
    "titlePg",
    "textDirection",
    "bidi",
    "rtlGutter",
    "docGrid",
    "printerSettings",
    "sectPrChange",
)
