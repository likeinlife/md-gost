"""Verify Word relationships and numbering after native conversion and postprocessing."""

from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pytest
from conftest import WorkFactory
from grid_span_helpers import W_NS
from test_helpers import MANIFEST

from gost_builder.ooxml import RELATIONSHIPS_NAMESPACE, WORD_TAG_PREFIX

pytestmark = pytest.mark.build
DOC = "word/document.xml"
WORD_ID = f"{WORD_TAG_PREFIX}id"
WORD_VAL = f"{WORD_TAG_PREFIX}val"
DESTINATION = "https://example.org/report?a=1&b=2"
ANCHOR = "приложение-результаты-экспериментов-по-настройке-задержки"
MAX_BOOKMARK_LENGTH = 40
NOTES = (
    "# Результаты\n\n"
    f"См. [методику]({DESTINATION}) и [обзор](#{ANCHOR}).[^a]\n\n"
    "[^a]: Время — от 1 до 2 с, условие A < B & C.\n\n"
    f"# Приложение А. Данные {{#{ANCHOR} .landscape}}\n\n"
    f"Подробности см. в [источнике]({DESTINATION}).^[Второе замечание.]\n"
)
LISTS = """# Проверка

- контроль;
- измерение.

Порядок действий:

1) получить данные;
2) обработать данные.

Повторное измерение:

1) сменить режим;
2) повторить измерение.

См. [@bib:item].

<!-- #bib:item Обработка данных. -->
"""


@pytest.fixture
def navigation(monkeypatch: pytest.MonkeyPatch, work: WorkFactory) -> Path:
    monkeypatch.setenv("PATH", "")
    completed, directory = work(NOTES, f"{MANIFEST}toc_depth = 4\n")
    assert completed.returncode == 0, completed.stdout + completed.stderr
    return directory / "out.docx"


def test_toc_and_bookmark_range(navigation: Path) -> None:
    with ZipFile(navigation) as archive:
        root = ET.fromstring(archive.read(DOC))
    field = root.find(".//w:sdtContent", W_NS)
    assert field is not None
    assert r'TOC \o "1-4"' in field.findtext(".//w:instrText", "", W_NS)
    kinds = [
        node.get(f"{WORD_TAG_PREFIX}fldCharType") for node in field.iterfind(".//w:fldChar", W_NS)
    ]
    assert kinds == ["begin", "separate", "end"]
    link = root.find(".//w:hyperlink[@w:anchor]", W_NS)
    assert link is not None
    anchor = link.get(f"{WORD_TAG_PREFIX}anchor")
    assert anchor
    assert len(anchor) <= MAX_BOOKMARK_LENGTH
    start = root.find(f'.//w:bookmarkStart[@w:name="{anchor}"]', W_NS)
    assert start is not None
    assert root.find(f'.//w:bookmarkEnd[@w:id="{start.get(WORD_ID)}"]', W_NS) is not None


def test_shared_external_target(navigation: Path) -> None:
    with ZipFile(navigation) as archive:
        root = ET.fromstring(archive.read(DOC))
        relations = ET.fromstring(archive.read("word/_rels/document.xml.rels"))
    external = [rel for rel in relations if rel.get("TargetMode") == "External"]
    assert [rel.get("Target") for rel in external] == [DESTINATION]
    attr = f"{{{RELATIONSHIPS_NAMESPACE}}}id"
    links = [link.get(attr) for link in root.iterfind(".//w:hyperlink", W_NS) if link.get(attr)]
    assert links == [external[0].get("Id")] * 2


def test_note_part_links_and_escaping(navigation: Path) -> None:
    with ZipFile(navigation) as archive:
        root = ET.fromstring(archive.read(DOC))
        notes = ET.fromstring(archive.read("word/footnotes.xml"))
    assert [note.get(WORD_ID) for note in notes] == ["-1", "0", "1", "2"]
    assert notes[0].find(".//w:separator", W_NS) is not None
    assert notes[1].find(".//w:continuationSeparator", W_NS) is not None
    targets = [ref.get(WORD_ID) for ref in root.iterfind(".//w:footnoteReference", W_NS)]
    assert targets == [note.get(WORD_ID) for note in notes[2:]]
    assert "Время – от 1 до 2 с, условие A < B & C." in "".join(notes[2].itertext())
    assert "Второе замечание." in "".join(notes[3].itertext())


def _labels(numbering: ET.Element) -> dict[str, str]:
    markers = {}
    for entry in numbering.findall("w:abstractNum", W_NS):
        marker = entry.find("w:lvl/w:lvlText", W_NS)
        assert marker is not None
        markers[entry.attrib[f"{WORD_TAG_PREFIX}abstractNumId"]] = marker.attrib[WORD_VAL]
    labels = {}
    for instance in numbering.findall("w:num", W_NS):
        ref = instance.find("w:abstractNumId", W_NS)
        assert ref is not None
        labels[instance.attrib[f"{WORD_TAG_PREFIX}numId"]] = markers[ref.attrib[WORD_VAL]]
    return labels


def test_separate_body_and_bibliography_markers(work: WorkFactory) -> None:
    manifest = f'{MANIFEST}profile = "dstu-2026"\nwork_type = "course-project"\n'
    completed, directory = work(LISTS, manifest)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    with ZipFile(directory / "out.docx") as archive:
        root = ET.fromstring(archive.read(DOC))
        labels = _labels(ET.fromstring(archive.read("word/numbering.xml")))
    numbers = [node.attrib[WORD_VAL] for node in root.iterfind(".//w:numPr/w:numId", W_NS)]
    assert [labels[number] for number in numbers] == ["–", "–", "%1)", "%1)", "%1)", "%1)", "%1."]
    assert numbers[2] == numbers[3] != numbers[4] == numbers[5]


def test_compact_preserves_spacing_in_lists_and_tables(navigation: Path) -> None:
    with ZipFile(navigation) as archive:
        styles = ET.fromstring(archive.read("word/styles.xml"))
    compact = styles.find('w:style[@w:styleId="Compact"]', W_NS)
    assert compact is not None
    assert compact.find('w:basedOn[@w:val="BodyText"]', W_NS) is not None
    spacing = compact.find("w:pPr/w:spacing", W_NS)
    assert spacing is not None
    assert spacing.get(f"{WORD_TAG_PREFIX}before") == "36"
    assert spacing.get(f"{WORD_TAG_PREFIX}after") == "36"
