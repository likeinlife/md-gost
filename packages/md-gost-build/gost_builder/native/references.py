"""Book-wide citations, references and error locations."""

import sys
from dataclasses import dataclass, field
from typing import NoReturn

from gost_core.markdown import Block, Document
from gost_core.markdown.inlines import Inline

from gost_builder.errors import BuildError
from gost_builder.native.bibliography import entry


def _fail(reason: str) -> NoReturn:
    raise BuildError(reason)


@dataclass
class Index:
    """Resolved labels and referenced resources for the writer."""

    labels: dict[str, str] = field(default_factory=dict)
    definitions: dict[str, str] = field(default_factory=dict)
    cited: dict[str, int] = field(default_factory=dict)
    notes: dict[str, tuple[Inline, ...]] = field(default_factory=dict)

    def note(self, key: str, block: Block) -> None:
        """Keep the inline syntax of each named footnote for later use."""
        if key in self.notes:
            message = f"Duplicate footnote definition: [^{key}]"
            _fail(message)
        self.notes[key] = block.inlines

    def define(self, label: str, number: str) -> None:
        """Reject multiple definitions even with lint disabled."""
        if label in self.labels:
            message = f"Duplicate cross-reference label: {label}"
            _fail(message)
        self.labels[label] = number

    def source(self, block: Block) -> None:
        """Register a bibliographic description."""
        key = f"bib:{block.meta['key']}"
        if key in self.definitions:
            message = f"Duplicate bibliography definition: {key}"
            _fail(message)
        self.definitions[key] = entry(block.meta["text"])

    def resolve(self, label: str) -> str:
        """Resolve one citation, assigning bibliography numbers by first use."""
        if label.startswith("bib:"):
            if label not in self.definitions:
                message = f"Undefined bibliography reference: [@{label}]"
                _fail(message)
            return str(self.cited.setdefault(label, len(self.cited) + 1))
        if label not in self.labels:
            message = f"Undefined cross-reference: [@{label}]"
            _fail(message)
        number = self.labels[label]
        return f"({number})" if label.startswith("eq:") else number


def assign_refs(documents: list[Document], index: Index) -> None:
    """Resolve all source references before generating resources."""
    for doc in documents:
        for span in doc.reference_spans():
            try:
                index.resolve(span.label)
            except BuildError as exc:
                _, line, column = span.lint_location()
                message = f"{doc.rel}:{line}:{column}: {exc}"
                raise BuildError(message) from exc
    _unused(index)


def _unused(index: Index) -> None:
    unused = sorted(index.definitions.keys() - index.cited.keys())
    if unused:
        labels = ", ".join(unused)
        sys.stderr.write(
            f"WARNING: declared but never cited, omitted from the reference list: {labels}\n",
        )
