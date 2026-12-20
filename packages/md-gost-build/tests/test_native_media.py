"""Verify the exported DrawingML relationships, dimensions and captions."""

from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pytest
from conftest import WorkFactory
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Cm
from gost_core.profile import Profile
from png_helpers import make_png

from gost_builder.errors import BuildError
from gost_builder.native.figures import Figure
from gost_builder.native.media import insert_picture
from gost_builder.native.renderers import Renderer
from gost_builder.native.word_styles import new_document
from gost_builder.postprocess.document import postprocess

SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0, 0, 120, 60">'
    b'<rect width="100" height="40" fill="red"/></svg>'
)
LEGEND = "1 — вход, 2 — выход"


def _write_mixed(root: Path) -> Path:
    image = root / "Схема 2.svg"
    image.write_bytes(SVG)
    make_png(root / "shot.png", 30, 30)
    doc = new_document(Profile.DSTU)
    renderer = Renderer(root, root / "img", prefer_vector=False)
    doc.add_heading("Обзор", level=1)
    first = Figure("shot.png", "image", "", "Окно", "1")
    second = Figure(image.name, "image", "", "Контекст", "А.1", {"width": "4cm"})
    insert_picture(doc, renderer.render(1, first))
    insert_picture(doc, renderer.render(2, second))
    doc.add_paragraph(LEGEND, "GOSTFigureLegend")
    output = root / "out.docx"
    doc.save(str(output))
    postprocess(output, profile=Profile.DSTU)
    return output


def test_mixed_media_preserve_aspect_and_legends(tmp_path: Path) -> None:
    doc = Document(str(_write_mixed(tmp_path)))
    captions = [para.text for para in doc.paragraphs]
    assert "Рисунок 1 – Окно" in captions
    legend = captions.index(LEGEND.replace("—", "–"))
    assert captions[legend + 1] == "Рисунок А.1 – Контекст"
    assert doc.inline_shapes[1].width == Cm(4)
    assert doc.inline_shapes[1].height == Cm(2)


def test_picture_style_reads_only_the_last_paragraph(tmp_path: Path) -> None:
    doc = new_document(None)
    image = tmp_path / "figure.svg"
    image.write_bytes(SVG)
    renderer = Renderer(tmp_path, tmp_path / "img", prefer_vector=True)
    figure = Figure(image.name, "image", "", "Обзор", "1")
    first = renderer.render(1, figure)
    insert_picture(doc, first)
    doc.add_heading("Раздел", level=1)
    insert_picture(doc, first)
    drawings = [para for para in doc.paragraphs if para.runs and not para.text]
    assert [para.style.name for para in drawings if para.style] == ["Body Text", "First Paragraph"]


def test_svg_reference_resolves_to_original_part(tmp_path: Path) -> None:
    with ZipFile(_write_mixed(tmp_path)) as package:
        root = ET.fromstring(package.read("word/document.xml"))
        rels = ET.fromstring(package.read("word/_rels/document.xml.rels"))
        svg = root.find(".//{*}svgBlip")
        assert svg is not None
        identifier = svg.get(qn("r:embed"))
        rel = next(node for node in rels if node.get("Id") == identifier)
        assert rel.attrib["Type"].endswith("/image")
        assert package.read("word/" + rel.attrib["Target"]) == SVG


@pytest.mark.parametrize("source", [b"<svg/>", b"<svg", b'<svg viewBox="0 0 10 0"/>'])
def test_broken_svg_reports_filename(tmp_path: Path, source: bytes) -> None:
    (tmp_path / "broken.svg").write_bytes(source)
    renderer = Renderer(tmp_path, tmp_path / "img", prefer_vector=True)
    broken = Figure("broken.svg", "image", "", "Схема", "1")
    with pytest.raises(BuildError, match=r"Invalid SVG broken\.svg"):
        insert_picture(new_document(None), renderer.render(1, broken))


@pytest.mark.build
def test_repeat_vector_with_different_sizes(work: WorkFactory, tmp_path: Path) -> None:
    """Resolve forward references and retain per-use dimensions of the same source."""
    (tmp_path / "схема.svg").write_bytes(SVG)
    completed, directory = work(
        "# Участки\n\nСм. рисунки [@fig:a] и [@fig:b].\n\n"
        '![Первый](схема.svg){#fig:a width="6cm"}\n\n'
        '![](схема.svg){#fig:b height="1cm" caption="Второй"}\n',
    )
    assert completed.returncode == 0, completed.stderr
    doc = Document(str(directory / "out.docx"))
    paragraphs = [para.text for para in doc.paragraphs]
    assert "См. рисунки 1 и 2." in paragraphs
    assert "Рисунок 1 – Первый" in paragraphs
    assert "Рисунок 2 – Второй" in paragraphs
    assert [item.width for item in doc.inline_shapes] == [Cm(6), Cm(2)]


def test_silent_renderer_never_reuses_an_old_plot(tmp_path: Path) -> None:
    images = tmp_path / "img"
    images.mkdir()
    make_png(images / "plot_01.png", 30, 30)
    renderer = Renderer(tmp_path, images, prefer_vector=False)
    with patch("gost_builder.native.renderers.subprocess.run") as execute:
        execute.return_value.returncode = 0
        with pytest.raises(BuildError, match=r"plot file not found: .*plot_01\.png"):
            renderer.render(1, Figure("", "plot", "pass", "График", "1"))
