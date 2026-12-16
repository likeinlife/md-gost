"""Helpers for frame geometry and designation checks."""

import re
from pathlib import Path
from types import MappingProxyType

from lxml.etree import _Element as Element
from lxml.etree import fromstring
from test_helpers import ENCODING

from gost_builder.frame import geometry, placement
from gost_builder.frame.constants import PART_FIRST
from gost_builder.frame.settings import VKR_CIPHER_EXAMPLE
from gost_builder.ooxml import WORD_NAMESPACE


def write_manifest(directory: Path, body: str) -> Path:
    path = directory / "book.toml"
    path.write_text(body, encoding=ENCODING)
    return path


def vkr_frame(designation: str | None = None) -> str:
    lines = [
        'chapters = ["a.md"]',
        'profile = "dstu-2026"',
        'work_type = "vkr-bachelor"',
        "[frame]",
    ]
    if designation is not None:
        lines.append(f'designation = "{designation}"')
    return "\n".join([*lines, ""])


def check_form(payload: bytes, part: str) -> None:
    _Form(payload, part).check()


def assert_cipher_run(payload: bytes) -> None:
    _Cipher(payload).check()


class _Form:
    """OOXML checks for one stamp drawing on the physical page edge."""

    _style = re.compile(
        r"margin-left:(?P<left>[0-9.]+)pt;"
        r"margin-top:(?P<top>[0-9.]+)pt;"
        r"width:(?P<width>[0-9.]+)pt;"
        r"height:(?P<height>[0-9.]+)pt",
    )
    _page_rel = (
        "mso-position-horizontal-relative:page",
        "mso-position-vertical-relative:page",
    )
    _expected = MappingProxyType(
        {
            "left": geometry.twips_as_pt(geometry.FRAME_LEFT_TWIPS),
            "top": geometry.twips_as_pt(geometry.FRAME_EDGE_TWIPS),
            "width": geometry.twips_as_pt(geometry.FRAME_WIDTH_TWIPS),
            "height": geometry.twips_as_pt(geometry.FRAME_HEIGHT_TWIPS),
        },
    )

    def __init__(self, payload: bytes, part: str) -> None:
        self._root = fromstring(payload)
        self._part = part

    def check(self) -> None:
        self._vml()
        self._drawing()

    def _vml(self) -> None:
        styles = [
            group.get("style") or ""
            for group in self._root.iter(f"{{{placement.VML}}}group")
            if "margin-left" in (group.get("style") or "")
        ]
        assert len(styles) == 1, self._part
        match = self._style.search(styles[0])
        assert match is not None, styles[0]
        assert match.groupdict() == dict(self._expected)
        assert all(token in styles[0] for token in self._page_rel)

    def _drawing(self) -> None:
        anchors = list(self._root.iter(f"{{{placement.DRAWING}}}anchor"))
        assert len(anchors) == 1, self._part
        self._offsets(anchors[0])
        self._extent(anchors[0])
        self._outer_group(anchors[0])

    def _offsets(self, box: Element) -> None:
        horizontal = self._position(box, "positionH")
        vertical = self._position(box, "positionV")
        assert horizontal.findtext(f"{{{placement.DRAWING}}}posOffset") == str(
            geometry.FRAME_LEFT_EMU,
        )
        assert vertical.findtext(f"{{{placement.DRAWING}}}posOffset") == str(
            geometry.FRAME_TOP_EMU,
        )

    def _position(self, box: Element, tag: str) -> Element:
        position = box.find(f"{{{placement.DRAWING}}}{tag}")
        assert position is not None
        origin = "page"
        if self._part == PART_FIRST:
            origin = "leftMargin" if tag == "positionH" else "topMargin"
        assert position.get("relativeFrom") == origin
        return position

    def _extent(self, box: Element) -> None:
        extent = box.find(f"{{{placement.DRAWING}}}extent")
        assert extent is not None
        assert extent.get("cx") == str(geometry.FRAME_WIDTH_EMU)
        assert extent.get("cy") == str(geometry.FRAME_HEIGHT_EMU)

    def _outer_group(self, box: Element) -> None:
        matched = False
        for properties in box.iter(f"{{{placement.WORD_GROUP}}}grpSpPr"):
            transform = properties.find(f"{{{placement.DRAWING_MAIN}}}xfrm")
            assert transform is not None
            extent = transform.find(f"{{{placement.DRAWING_MAIN}}}ext")
            child = transform.find(f"{{{placement.DRAWING_MAIN}}}chExt")
            if extent is None or child is None:
                continue
            if int(extent.get("cx", "0")) < geometry.FRAME_WIDTH_EMU // 2:
                continue
            assert extent.get("cx") == str(geometry.FRAME_WIDTH_EMU)
            assert extent.get("cy") == str(geometry.FRAME_HEIGHT_EMU)
            matched = True
        assert matched, self._part


class _Cipher:
    """Stamp run that carries the VKR explanatory-note cipher."""

    _text = f"{{{WORD_NAMESPACE}}}t"
    _props = f"{{{WORD_NAMESPACE}}}rPr"
    _fonts = f"{{{WORD_NAMESPACE}}}rFonts"
    _size = f"{{{WORD_NAMESPACE}}}sz"
    _italic = f"{{{WORD_NAMESPACE}}}i"
    _ascii = f"{{{WORD_NAMESPACE}}}ascii"
    _size_attr = f"{{{WORD_NAMESPACE}}}val"
    _twenty = "40"

    def __init__(self, payload: bytes) -> None:
        self._root = fromstring(payload)

    def check(self) -> None:
        found = [
            node
            for node in self._root.findall(f".//{self._text}")
            if node.text == VKR_CIPHER_EXAMPLE
        ]
        assert found
        props = self._run_props(found[0])
        self._font(props)
        self._pt_size(props)

    def _run_props(self, node: Element) -> Element:
        run = node.getparent()
        assert run is not None
        props = run.find(self._props)
        assert props is not None
        return props

    def _font(self, props: Element) -> None:
        fonts = props.find(self._fonts)
        assert fonts is not None
        assert fonts.get(self._ascii) == "Arial"
        assert props.find(self._italic) is not None

    def _pt_size(self, props: Element) -> None:
        size = props.find(self._size)
        assert size is not None
        assert size.get(self._size_attr) == self._twenty
