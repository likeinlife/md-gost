"""Heading titles, attributes and source ranges shared by the editor and the writer."""

import re
from dataclasses import dataclass, replace

from gost_core.markdown.identifiers import automatic_id
from gost_core.markdown.metadata import QUOTED_ATTRIBUTE, attribute_tokens
from gost_core.markdown.syntax import HEADING

ATTRIBUTES = re.compile(r"\s*\{(?=[.#-]|[\w:-]+=)(?P<body>(?:[^{}'\"]|\"[^\"]*\"|'[^']*')*)\}$")
IDENTIFIER = re.compile(r"(?:^|\s)#(?P<key>[^\s{}]+)")


def _blank(match: re.Match[str]) -> str:
    return " " * len(match[0])


@dataclass(frozen=True)
class HeadingSource:
    """Keep the original title separate from its optional explicit identifier."""

    level: int
    text: str
    start: int
    attrs: tuple[str, ...] = ()
    anchor: str = ""
    anchor_start: int = 0

    @classmethod
    def read(cls, line: str) -> "HeadingSource":
        """Extract title and attribute locations in Unicode code points."""
        heading = _match(line)
        start = heading.start("text")
        attributes = ATTRIBUTES.search(line, start, heading.end("text"))
        end = attributes.start() if attributes else heading.end("text")
        title = re.sub(r"\s+#+$", "", line[start:end]).rstrip()
        return cls(len(heading["hashes"]), title, start).with_attrs(attributes)

    def with_attrs(self, attributes: re.Match[str] | None) -> "HeadingSource":
        """Ignore hashes inside quoted values when locating an explicit anchor."""
        if attributes is None:
            return self
        attrs = tuple(map(_attribute, attribute_tokens(attributes["body"])))
        match = IDENTIFIER.search(QUOTED_ATTRIBUTE.sub(_blank, attributes["body"]))
        if match is None:
            return replace(self, attrs=attrs)
        position = attributes.start("body") + match.start("key")
        return replace(self, attrs=attrs, anchor=match["key"], anchor_start=position)

    def identifier(self, used: set[str]) -> str:
        """Assign the same identifier in book order for editor jumps and Word links."""
        key = self.anchor or automatic_id(self.text, used)
        used.add(key)
        return key


def _attribute(token: re.Match[str]) -> str:
    if token["key"]:
        return f"{token['key']}={token['value']}"
    return token[0]


def _match(line: str) -> re.Match[str]:
    heading = HEADING.match(line)
    if heading is None:
        message = "heading line does not match"
        raise ValueError(message)
    return heading
