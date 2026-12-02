"""Keep bookmarks, their field references and drawing IDs unique across Word chapters."""

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from itertools import count

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.sections import word_tag

DRAWING = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr"
BOOKMARK = word_tag("bookmarkStart")
ID = "id"
WORD_ID = word_tag(ID)
NAME = word_tag("name")
FIELD_TARGET = re.compile(
    r'(\b(?:REF|PAGEREF|NOTEREF)\s+|\\[lb]\s+)("?[\w]+"?)',
    re.IGNORECASE,
)


def _max_id(root: Element, tag: str, attribute: str) -> int:
    identifiers = (node.get(attribute, "") for node in root.iter(tag))
    numbers = map(int, filter(str.isdecimal, identifiers))
    return max(numbers, default=0)


def _drawing_ids(root: Element, host: dict[str, bytes]) -> Iterator[int]:
    largest = _max_id(root, DRAWING, ID)
    for path, payload in host.items():
        if path.startswith(("word/header", "word/footer")) and path.endswith(".xml"):
            drawing = _max_id(etree.fromstring(payload), DRAWING, ID)
            largest = max(drawing, largest)
    return count(largest + 1)


@dataclass
class DocumentIds:
    """Allocate names and numbers in the scope of the complete document."""

    bookmarks: Iterator[int]
    drawings: Iterator[int]
    names: set[str]

    @classmethod
    def from_document(cls, root: Element, host: dict[str, bytes]) -> "DocumentIds":
        """Reserve all IDs in generated content."""
        original = (node.get(NAME, "") for node in root.iter(BOOKMARK))
        names = set(map(str.casefold, original))
        bookmarks = count(_max_id(root, BOOKMARK, WORD_ID) + 1)
        return cls(bookmarks, _drawing_ids(root, host), names)


@dataclass
class ChapterIds:
    """Rebase IDs within one occurrence, including repeated use of the same source."""

    document: DocumentIds
    format_instruction: Callable[[str], str]
    names: dict[str, str] = field(default_factory=dict)

    def reserve(self, root: Element) -> None:
        """Choose bookmark names before rewriting hyperlinks and REF fields."""
        for bookmark in root.iter(BOOKMARK):
            original = bookmark.get(NAME, "")
            key = original.casefold()
            if key in self.names:
                continue
            name = original
            while name.casefold() in self.document.names:
                name = f"MDGostBookmark{next(self.document.bookmarks)}"
            self.names[key] = name
            self.document.names.add(name.casefold())

    def apply(self, root: Element) -> None:
        """Map ranges, hyperlink destinations, fields and drawing properties together."""
        self.reserve(root)
        numbers: dict[str, str] = {}
        for node in root.iter(BOOKMARK, word_tag("bookmarkEnd")):
            original = node.get(WORD_ID, "")
            if original not in numbers:
                numbers[original] = str(next(self.document.bookmarks))
            node.set(WORD_ID, numbers[original])
            self._rename(node, NAME)
        for drawing in root.iter(DRAWING):
            drawing.set(ID, str(next(self.document.drawings)))
        for link in root.iter(word_tag("hyperlink")):
            self._rename(link, word_tag("anchor"))
        self._fields(root)

    def _rename(self, node: Element, attribute: str) -> None:
        original = node.get(attribute)
        if original is not None:
            node.set(attribute, self.names.get(original.casefold(), original))

    def _fields(self, root: Element) -> None:
        for node in root.iter(word_tag("fldSimple")):
            instruction = word_tag("instr")
            node.set(instruction, self._instruction(node.get(instruction, "")))
        for pieces in _complex_fields(root):
            self._update_field(pieces)

    def _instruction(self, original: str) -> str:
        return self.format_instruction(FIELD_TARGET.sub(self._target, original))

    def _update_field(self, pieces: list[Element]) -> None:
        original = "".join(piece.text or "" for piece in pieces)
        translated = self._instruction(original)
        if translated != original:
            for piece in pieces:
                piece.text = ""
            pieces[0].text = translated

    def _target(self, matched: re.Match[str]) -> str:
        original = matched[2].strip('"')
        name = self.names.get(original.casefold(), original)
        return matched[1] + matched[2].replace(original, name)


def _complex_fields(root: Element) -> Iterator[list[Element]]:
    stack: list[list[Element]] = []
    for node in root.iter(word_tag("fldChar"), word_tag("instrText")):
        match node.get(word_tag("fldCharType")), bool(stack):
            case "begin", _:
                stack.append([])
            case "end", True:
                yield stack.pop()
            case None, True:
                stack[-1].append(node)
