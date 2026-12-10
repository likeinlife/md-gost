"""Generate the editor schema for book.toml from the manifest configuration."""

import json
from dataclasses import MISSING, fields
from pathlib import Path
from types import MappingProxyType
from typing import Any

from gost_builder.frame.settings import DEFAULTS
from gost_builder.manifest import MAX_TOC_DEPTH, MIN_TOC_DEPTH, PAGE_NUMBER_PATTERN, Manifest

TYPE = "type"
STRING = "string"
SCALAR_TYPES: MappingProxyType[Any, str] = MappingProxyType({str: STRING, bool: "boolean"})
SCHEMA_PATH = Path(__file__).resolve().parent / "book.schema.json"


def make_schema() -> dict[str, Any]:
    """Describe supported manifest fields and their actual defaults."""
    properties: dict[str, Any] = {}
    required = []
    for manifest_field in fields(Manifest):
        name = manifest_field.name
        schema = {
            "description": manifest_field.metadata["description"],
            **_field_schema(name, manifest_field.type),
        }
        if manifest_field.default is MISSING:
            required.append(name)
        else:
            schema["default"] = manifest_field.default
        properties[name] = schema
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Манифест book.toml",
        "description": "Настройки сборки документа md-to-gost.",
        TYPE: "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


def _field_schema(name: str, annotation: type | str) -> dict[str, Any]:
    if name == "chapters":
        return {TYPE: "array", "items": {TYPE: STRING}, "minItems": 1}
    if name == "frame":
        return {"oneOf": [{TYPE: "boolean"}, _frame_schema()]}
    if name == "page_numbers":
        return {"oneOf": [{TYPE: "boolean"}, {TYPE: STRING, "pattern": PAGE_NUMBER_PATTERN}]}
    if name == "toc_depth":
        return {TYPE: "integer", "minimum": MIN_TOC_DEPTH, "maximum": MAX_TOC_DEPTH}
    return {TYPE: SCALAR_TYPES[annotation]}


def _frame_schema() -> dict[str, Any]:
    properties: dict[str, Any] = {}
    for name, default in DEFAULTS.items():
        properties[name] = {TYPE: [STRING, "integer"], "default": default}
    return {TYPE: "object", "properties": properties, "additionalProperties": False}


if __name__ == "__main__":
    SCHEMA_PATH.write_text(
        f"{json.dumps(make_schema(), ensure_ascii=False, indent=2)}\n",
        encoding="utf-8",
    )
