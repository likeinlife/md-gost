"""Keep the existing Word samples as independent end-to-end reference documents."""

import shutil
import tomllib
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pytest
from docx.oxml.ns import qn
from test_helpers import EXAMPLE, build

pytestmark = pytest.mark.build
SAMPLES = ("lab", "course-paper", "course-project", "vkr-bachelor")
MATH_OPERATORS = frozenset(qn(f"m:{name}") for name in ("f", "sSub", "sSup", "sSubSup", "nary"))
MARGINS = ("top", "right", "bottom", "left")
PARTS = ("w:headerReference", "w:footerReference")
TextAndFields = tuple[str, tuple[str, ...]]


def _text(element: ET.Element) -> str:
    """Compare visible characters without depending on run boundaries."""
    parts: list[str] = []
    for node in element.iter():
        if node.tag == qn("w:t"):
            parts.append(node.text or "")
        elif node.tag == qn("w:br"):
            parts.append("\f" if node.get(qn("w:type")) == "page" else "\n")
        elif node.tag == qn("w:tab"):
            parts.append("\t")
    return "".join(parts)


def _paragraphs(root: ET.Element) -> list[tuple[str, str]]:
    paragraphs: list[tuple[str, str]] = []
    for paragraph in root.iter(qn("w:p")):
        text = _text(paragraph)
        # Word allows a section break on the last text paragraph or on its own line.
        if not text and paragraph.find(".//" + qn("w:sectPr")) is not None:
            continue
        style = paragraph.find(".//" + qn("w:pStyle"))
        name = style.get(qn("w:val"), "") if style is not None else ""
        paragraphs.append((name, text))
    return paragraphs


def _tables(root: ET.Element) -> list[list[list[str]]]:
    return [
        [[_text(cell) for cell in row.findall(qn("w:tc"))] for row in table.findall(qn("w:tr"))]
        for table in root.iter(qn("w:tbl"))
    ]


def _equations(root: ET.Element) -> list[tuple[str, list[str]]]:
    return [
        (
            "".join(token.text or "" for token in expr.iter(qn("m:t"))),
            [node.tag for node in expr.iter() if node.tag in MATH_OPERATORS],
        )
        for expr in root.iter(qn("m:oMath"))
    ]


def _fields(root: ET.Element) -> tuple[str, ...]:
    return tuple(" ".join((node.text or "").split()) for node in root.iter(qn("w:instrText")))


def _margins(section: ET.Element) -> tuple[str, ...]:
    margins = section.find(qn("w:pgMar"))
    assert margins is not None
    return tuple(margins.attrib[qn(f"w:{side}")] for side in MARGINS)


def _header_footer(archive: ZipFile, section: ET.Element) -> dict[tuple[str, str], TextAndFields]:
    """Follow each reference by role, independent of filenames and relationship IDs."""
    relations = ET.fromstring(archive.read("word/_rels/document.xml.rels"))
    targets = {rel.attrib["Id"]: rel.attrib["Target"] for rel in relations}
    parts: dict[tuple[str, str], TextAndFields] = {}
    for tag in PARTS:
        for ref in section.findall(qn(tag)):
            target = targets[ref.attrib[qn("r:id")]]
            root = ET.fromstring(archive.read(f"word/{target}"))
            parts[tag, ref.attrib[qn("w:type")]] = _text(root), _fields(root)
    return parts


def _sections(archive: ZipFile, root: ET.Element) -> list[dict[str, object]]:
    sections: list[dict[str, object]] = []
    for section in root.iter(qn("w:sectPr")):
        paper = section.find(qn("w:pgSz"))
        assert paper is not None
        sections.append(
            {
                "size": (paper.attrib[qn("w:w")], paper.attrib[qn("w:h")]),
                "margins": _margins(section),
                "first_page": section.find(qn("w:titlePg")) is not None,
                "headers_and_footers": _header_footer(archive, section),
            },
        )
    return sections


def _structure(path: Path) -> dict[str, object]:
    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
        return {
            "paragraphs": _paragraphs(root),
            "tables": _tables(root),
            "equations": _equations(root),
            "fields": _fields(root),
            "sections": _sections(archive, root),
            "drawings": len(list(root.iter(qn("w:drawing")))),
        }


@pytest.mark.parametrize("name", SAMPLES)
def test_example_matches_reference(name: str, tmp_path: Path) -> None:
    """Build a clean copy with lint enabled, keeping the reference out of that copy."""
    source = EXAMPLE.parent / name
    output = tomllib.loads((source / "book.toml").read_text(encoding="utf-8"))["output"]
    destination = tmp_path / name
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns(".md-to-gost", output))
    completed = build(destination, lint=True)
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    reference = _structure(source / output)
    actual = _structure(destination / output)
    for key, expected in reference.items():
        assert actual[key] == expected, f"{name}: {key}"
