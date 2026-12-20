"""Only the final package should reach disk, even with an annotation and title sheets."""

import shutil
from pathlib import Path
from zipfile import ZipFile

import pytest
from test_helpers import EXAMPLE

from gost_builder.front_pages import hide_front_page_numbers
from gost_builder.inserts.format_parts import DOCUMENT, DOCUMENT_RELS
from gost_builder.ooxml import RELATIONSHIPS_NAMESPACE, WORD_NAMESPACE
from gost_builder.pipeline import build


@pytest.mark.parametrize("name", ["lab", "course-paper", "vkr-bachelor"])
def test_single_disk_archive(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    work = tmp_path / name
    shutil.copytree(EXAMPLE.parent / name, work, ignore=shutil.ignore_patterns(".md-to-gost"))
    writes: list[str] = []
    close = ZipFile.close

    def record(archive: ZipFile) -> None:
        if archive.fp and archive.mode == "w" and archive.filename:
            writes.append(Path(archive.filename).name)
        close(archive)

    monkeypatch.setattr(ZipFile, "close", record)
    result = build(work, lint_enabled=False)
    assert writes == ["document.docx"]
    with ZipFile(result) as package:
        assert package.testzip() is None


@pytest.mark.parametrize("framed", [True, False])
def test_front_fields_stop_at_start_of_framed_section(*, framed: bool) -> None:
    header = "header_frame1.xml" if framed else "header.xml"
    field = '<w:fldSimple w:instr="PAGE"/>'
    body = (
        f'<w:document xmlns:w="{WORD_NAMESPACE}" xmlns:r="{RELATIONSHIPS_NAMESPACE}">'
        f"<w:body><w:p>{field}</w:p><w:p><w:pPr><w:sectPr/></w:pPr></w:p>"
        f'<w:p>{field}</w:p><w:sectPr><w:headerReference r:id="rId1"/></w:sectPr>'
        "</w:body></w:document>"
    )
    links = f'<Relationships><Relationship Id="rId1" Target="{header}"/></Relationships>'
    parts = {DOCUMENT: body.encode(), DOCUMENT_RELS: links.encode()}
    hide_front_page_numbers(parts)
    assert parts[DOCUMENT].count(b"PAGE") == (1 if framed else 2)
