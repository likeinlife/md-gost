"""Notes share a single part across all Markdown and native Word chapters."""

import pytest
from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.errors import BuildError
from gost_builder.frame.constants import CT
from gost_builder.frame.sections import word_tag
from gost_builder.inserts.format_parts import register_word_part, xml_part
from gost_builder.inserts.notes import import_notes
from gost_builder.inserts.opc import CONTENT_TYPES, xml_bytes

_ID = word_tag("id")
_ENDNOTE = "endnote"
_FIRST = "1"


def _package(kind: str) -> dict[str, bytes]:
    package = {CONTENT_TYPES: f'<Types xmlns="{CT}"/>'.encode()}
    collection = f"{kind}s"
    path = f"word/{collection}.xml"
    register_word_part(package, collection, path, f"application/x-{collection}+xml")
    notes = etree.Element(word_tag(collection))
    separator = {_ID: "-1", word_tag("type"): "separator"}
    etree.SubElement(notes, word_tag(kind), separator)
    etree.SubElement(notes, word_tag(kind), {_ID: _FIRST})
    package[path] = xml_bytes(notes)
    return package


def _body(kind: str, identifier: str) -> Element:
    body = etree.Element(word_tag("body"))
    etree.SubElement(body, word_tag(f"{kind}Reference"), {_ID: identifier})
    return body


@pytest.mark.parametrize("kind", ["footnote", _ENDNOTE])
def test_existing_notes_keep_ids_and_separator(kind: str) -> None:
    host = _package(kind)
    body = _body(kind, _FIRST)
    adapted: list[Element] = []
    import_notes(host, _package(kind), body, adapted.append)
    notes = xml_part(host, f"{kind}s")
    assert notes is not None
    assert [note.get(_ID) for note in notes] == ["-1", _FIRST, "2"]
    assert body[0].get(_ID) == "2"
    assert len(adapted) == 1


def test_missing_note_definition_reports_its_id() -> None:
    adapted: list[Element] = []
    with pytest.raises(BuildError, match="42"):
        import_notes(
            _package(_ENDNOTE),
            _package(_ENDNOTE),
            _body(_ENDNOTE, "42"),
            adapted.append,
        )


def test_new_endnotes_part_is_registered() -> None:
    host = _package("footnote")
    adapted: list[Element] = []
    import_notes(host, _package(_ENDNOTE), _body(_ENDNOTE, _FIRST), adapted.append)
    notes = xml_part(host, "endnotes")
    assert notes is not None
    assert [note.get(_ID) for note in notes] == ["-1", _FIRST]
