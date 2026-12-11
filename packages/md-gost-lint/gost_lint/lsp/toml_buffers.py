"""Open ``book.toml`` / ``mdlint.toml`` buffers for completion."""

from pathlib import Path
from typing import ClassVar, Protocol

from lsprotocol import types
from pygls import uris
from pygls.workspace.position_codec import PositionCodec

from gost_lint.lsp.completion_toml import BOOK, MDLINT, TomlBuffer, TomlText

NAMES = frozenset((BOOK, MDLINT))


class _TextDocument(Protocol):
    """Workspace buffer fields used when remembering a TOML file."""

    path: str
    version: int | None

    @property
    def source(self) -> str:
        """Return the buffer text."""


class _Store:
    """Mutable open-buffer map kept off the module constant list."""

    buffers: ClassVar[dict[Path, TomlBuffer]] = {}


def remember_document(buffer: _TextDocument, uri: str) -> None:
    """Remember from a workspace text document when the URI is a file."""
    if not uri.startswith("file:"):
        return
    remember(Path(buffer.path).resolve(), uri, buffer.source, buffer.version)


def remember(path: Path, uri: str, source: str, version: int | None) -> None:
    """Keep a supported config buffer for completion."""
    if path.suffix.lower() == ".toml" and path.name.casefold() in NAMES:
        _Store.buffers[path] = TomlBuffer(uri, version, path, source)


def forget(path: Path) -> None:
    """Drop a closed config buffer."""
    _Store.buffers.pop(path, None)


def text_at(uri: str, position: types.Position, codec: PositionCodec) -> TomlText | None:
    """Return caret context for a supported open config file."""
    path = uris.to_fs_path(uri)
    if path is None:
        return None
    opened = _Store.buffers.get(Path(path).resolve())
    if opened is None:
        return None
    lines = opened.text.splitlines()
    point = codec.position_from_client_units([*lines, ""], position)
    return TomlText(opened.path, lines, point.line, point.character)
