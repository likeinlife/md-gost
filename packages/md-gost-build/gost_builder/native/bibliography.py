"""Format the three structured citation types recognized by the linter."""

from collections.abc import Mapping

from gost_core.bibliography import parse_entry

from gost_builder.errors import BuildError

Fields = Mapping[str, str]


def _book(fields: Fields) -> str:
    parts: list[str] = []
    if all(name in fields for name in ("place", "publisher", "year")):
        parts.append("{place} : {publisher}, {year}.".format_map(fields))
    pages = fields.get("pages")
    if pages:
        parts.append(f"{pages} с.")
    isbn = fields.get("isbn")
    if isbn:
        parts.append(f"ISBN {isbn}.")
    return "".join(f" – {part}" for part in parts)


def _issue(fields: Fields) -> str:
    identifiers = (("volume", "Т. "), ("issue", "№ "))
    parts: list[str] = []
    for key, prefix in identifiers:
        field = fields.get(key)
        if field:
            parts.append(prefix + field)
    return ", ".join(parts)


def _article(fields: Fields) -> str:
    parts: list[str] = []
    year = fields.get("year")
    if year:
        parts.append(f"{year}.")
    issue = _issue(fields)
    if issue:
        parts.append(f"{issue}.")
    pages = fields.get("pages")
    if pages:
        parts.append(f"С. {pages}.")
    doi = fields.get("doi")
    if doi:
        parts.append(f"DOI {doi}.")
    return "".join(f" – {part}" for part in parts)


def _web(fields: Fields) -> str:
    url = " – URL: {url}".format_map(fields) if "url" in fields else ""
    accessed = fields.get("accessed")
    if accessed:
        return f"{url} (дата обращения: {accessed})."
    return url


def _title(fields: Fields) -> str:
    parts = fields.get("author"), fields.get("title")
    title = " ".join(filter(None, parts))
    publisher = fields.get("journal") or fields.get("site")
    if publisher:
        return f"{title} // {publisher}"
    return title


def entry(text: str) -> str:
    """Keep free-form descriptions verbatim."""
    if not text:
        message = "Empty bibliography definition"
        raise BuildError(message)
    parsed = parse_entry(text)
    if parsed is None:
        return text
    format_tail = {"book": _book, "article": _article, "web": _web}
    tail = format_tail[parsed.kind](parsed.fields)
    return f"{_title(parsed.fields)}.{tail}"
