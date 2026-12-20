"""A4 form 2 / 2a frame insets from the physical page edge."""

from frame_helpers import check_form
from lxml.etree import fromstring

from gost_builder.frame import geometry
from gost_builder.frame.constants import PART_DEFAULT, PART_FIRST
from gost_builder.frame.headers import build_headers
from gost_builder.frame.sections import word_tag
from gost_builder.frame.settings import DEFAULTS


class Twips:
    """25 mm left / 5 mm other edges from the physical A4 page edge (§ 5.1)."""

    left = 1418
    edge = 284
    width = 10205
    height = 16272


def test_page_size() -> None:
    assert dict(geometry.PG_SZ) == {"w": "11907", "h": "16840", "code": "9"}


def test_text_margins() -> None:
    # Left 30 mm (GOST text field) so content clears the 25 mm frame line.
    assert geometry.PG_MAR["left"] == "1701"
    assert geometry.PG_MAR["right"] == "709"
    assert geometry.PG_MAR["top"] == "567"
    assert geometry.PG_MAR["bottom"] == "1559"


def test_frame_insets() -> None:
    left = round(geometry.FRAME_LEFT_MM * geometry.TWIPS_PER_CM / 10)
    edge = round(geometry.FRAME_EDGE_MM * geometry.TWIPS_PER_CM / 10)
    assert geometry.FRAME_LEFT_TWIPS == left == Twips.left
    assert geometry.FRAME_EDGE_TWIPS == edge == Twips.edge


def test_frame_size() -> None:
    page_w = int(geometry.PG_SZ["w"])
    page_h = int(geometry.PG_SZ["h"])
    assert geometry.FRAME_WIDTH_TWIPS == page_w - Twips.left - Twips.edge == Twips.width
    assert geometry.FRAME_HEIGHT_TWIPS == page_h - 2 * Twips.edge == Twips.height


def test_form_two() -> None:
    first, _default = build_headers(dict(DEFAULTS))
    check_form(first, PART_FIRST)


def test_stamp_title_has_no_first_line_indent() -> None:
    title = "Курсовая работа. Сравнение способов кэширования"
    first, _default = build_headers({**DEFAULTS, "title": title})
    header = fromstring(first)
    for variant in ("Choice", "Fallback"):
        drawing = next(header.iter(f"{{*}}{variant}"))
        text = next(node for node in drawing.iter(word_tag("t")) if node.text == title)
        paragraph = next(text.iterancestors(word_tag("p")))
        indent = paragraph.find(f"{word_tag('pPr')}/{word_tag('ind')}")
        assert indent is not None
        assert indent.get(word_tag("firstLine")) == "0"


def test_form_two_a() -> None:
    _first, default = build_headers(dict(DEFAULTS))
    check_form(default, PART_DEFAULT)
