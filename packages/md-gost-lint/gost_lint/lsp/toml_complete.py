"""Wire TOML config completions into the language server."""

from collections.abc import Callable

from lsprotocol import types

from gost_lint.lsp.completion import Suggestion
from gost_lint.lsp.completion_toml import toml_suggestions
from gost_lint.lsp.session import GostServer
from gost_lint.lsp.toml_buffers import text_at

ItemBuilder = Callable[[list[str], int, Suggestion], types.CompletionItem]


def toml_completion_items(
    server: GostServer,
    request: types.CompletionParams,
    build: ItemBuilder,
) -> list[types.CompletionItem]:
    """Return completion items for an open ``book.toml`` / ``mdlint.toml``."""
    toml = text_at(
        request.text_document.uri,
        request.position,
        server.workspace.position_codec,
    )
    if toml is None:
        return []
    return [build(toml.lines, toml.line, suggestion) for suggestion in toml_suggestions(toml)]
