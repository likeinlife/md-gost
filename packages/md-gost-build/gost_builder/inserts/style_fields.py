"""Keep STYLEREF and SEQ fields bound to the styles and counters of their own chapter."""

import re
from dataclasses import dataclass, field

from lxml.etree import _Element as Element

from gost_builder.frame.sections import word_tag
from gost_builder.inserts.format_parts import WORD_VAL
from gost_builder.inserts.style_defaults import STYLE_ID, STYLE_TAG

FIELD = re.compile(
    r'^(?P<prefix>\s*(?P<field>STYLEREF|SEQ)\s+)(?:"(?P<quoted>[^"]+)"|(?P<bare>[^\s\\]+))',
    re.IGNORECASE,
)
HEADING = re.compile(r"heading\s*([1-9])", re.IGNORECASE)


@dataclass
class StyleFields:
    """Field operands can use either a localized style name or a numeric heading level."""

    prefix: str
    styles: dict[str, str] = field(default_factory=dict)
    sequences: dict[str, str] = field(default_factory=dict)

    @classmethod
    def read(cls, root: Element, prefix: str) -> "StyleFields":
        """Save source aliases before styles obtain their chapter-specific names."""
        fields = cls(prefix)
        for style in root.iter(STYLE_TAG):
            fields._index_style(style)
        return fields

    def rewrite(self, instruction: str) -> str:
        """Translate just the first operand while preserving field switches and other fields."""
        return FIELD.sub(self._replace, instruction, count=1)

    def _index_style(self, style: Element) -> None:
        sid = style.attrib[STYLE_ID]
        name = style.find(word_tag("name"))
        display = sid if name is None else name.get(WORD_VAL, sid)
        for alias in _names(style, display):
            self.styles[alias.casefold()] = self.prefix + display

    def _replace(self, matched: re.Match[str]) -> str:
        name = (matched["quoted"] or matched["bare"]).casefold()
        if matched["field"].upper() == "SEQ":
            translated = self._sequence(name)
        else:
            if name not in self.styles:
                return matched[0]
            translated = f'"{self.styles[name]}"'
        return matched["prefix"] + translated

    def _sequence(self, name: str) -> str:
        if name not in self.sequences:
            serial = len(self.sequences) + 1
            self.sequences[name] = f"{self.prefix}Seq{serial}"
        return self.sequences[name]


def _names(style: Element, display: str) -> list[str]:
    sid = style.attrib[STYLE_ID]
    names = [sid, display]
    aliases = style.find(word_tag("aliases"))
    if aliases is not None:
        alternate = aliases.get(WORD_VAL, "").split(",")
        names.extend(map(str.strip, alternate))
    match = HEADING.fullmatch(display) or HEADING.fullmatch(sid)
    if match:
        names.append(match[1])
    return names
