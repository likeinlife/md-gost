"""Generate the editor schema for book.toml from the manifest configuration."""

import json
from dataclasses import MISSING, fields
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import Any

from gost_builder.frame.settings import DEFAULTS
from gost_builder.front import FRONT, VKR_TYPES, Role
from gost_builder.manifest import MAX_TOC_DEPTH, MIN_TOC_DEPTH, PAGE_NUMBER_PATTERN, Manifest
from gost_builder.profile import Profile, Setting, WorkType

TYPE = "type"
STRING = "string"
DESC = "description"
PROPS = "properties"
NEED = "required"
WHEN = "if"
THEN = "then"
SCALAR_TYPES: MappingProxyType[Any, str] = MappingProxyType({str: STRING, bool: "boolean"})
SCHEMA_PATH = Path(__file__).resolve().parent / "book.schema.json"


def make_schema() -> dict[str, Any]:
    """Describe supported manifest fields and their actual defaults."""
    properties: dict[str, Any] = {}
    required = []
    for manifest_field in fields(Manifest):
        name = manifest_field.name
        schema = {
            DESC: manifest_field.metadata[DESC],
            **_field_schema(name, manifest_field.type),
        }
        if manifest_field.default is MISSING:
            required.append(name)
        elif manifest_field.default is not None:
            schema["default"] = manifest_field.default
        properties[name] = schema
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Манифест book.toml",
        DESC: "Настройки сборки документа md-to-gost.",
        TYPE: "object",
        PROPS: properties,
        NEED: required,
        "additionalProperties": False,
        "allOf": _profile_rules(),
    }


def _field_schema(name: str, annotation: type | str) -> dict[str, Any]:
    if name == Setting.PROFILE:
        return _choice_schema(Profile)
    if name == Setting.WORK_TYPE:
        return _choice_schema(WorkType)
    if name == FRONT:
        descriptions = {
            Role.TITLE: "Файл титульного листа, .docx.",
            Role.ASSIGNMENT: "Файл бланка задания, .docx.",
            Role.ANNOTATION: "Файл аннотации, .md или .docx.",
        }
        properties = {role.value: {TYPE: STRING, DESC: descriptions[role]} for role in Role}
        return {
            TYPE: "object",
            PROPS: properties,
            NEED: [role.value for role in Role],
            "additionalProperties": False,
        }
    layout = _layout_schema(name)
    if layout is not None:
        return layout
    return {TYPE: SCALAR_TYPES[annotation]}


def _choice_schema(kind: type[StrEnum]) -> dict[str, Any]:
    return {TYPE: STRING, "enum": [member.value for member in kind]}


def _layout_schema(name: str) -> dict[str, Any] | None:
    if name == "chapters":
        return {TYPE: "array", "items": {TYPE: STRING}, "minItems": 1}
    if name == "frame":
        return {"oneOf": [{TYPE: "boolean"}, _frame_schema()]}
    if name == "page_numbers":
        return {"oneOf": [{TYPE: "boolean"}, {TYPE: STRING, "pattern": PAGE_NUMBER_PATTERN}]}
    if name == "toc_depth":
        return {TYPE: "integer", "minimum": MIN_TOC_DEPTH, "maximum": MAX_TOC_DEPTH}
    return None


def _profile_rules() -> list[dict[str, Any]]:
    profile = Setting.PROFILE.value
    work_type = Setting.WORK_TYPE.value
    has_profile = {NEED: [profile]}
    has_work_type = {NEED: [work_type]}
    vkr = {
        PROPS: {work_type: {"enum": [kind.value for kind in VKR_TYPES]}},
        NEED: [work_type],
    }
    return [
        {
            WHEN: {PROPS: {profile: {"const": Profile.DSTU.value}}, **has_profile},
            THEN: has_work_type,
        },
        {WHEN: has_work_type, THEN: has_profile},
        {WHEN: vkr, THEN: {NEED: [FRONT]}},
        {WHEN: {NEED: [FRONT]}, THEN: vkr},
    ]


def _frame_schema() -> dict[str, Any]:
    properties: dict[str, Any] = {}
    for name, default in DEFAULTS.items():
        properties[name] = {TYPE: [STRING, "integer"], "default": default}
    return {TYPE: "object", PROPS: properties, "additionalProperties": False}


if __name__ == "__main__":
    SCHEMA_PATH.write_text(
        f"{json.dumps(make_schema(), ensure_ascii=False, indent=2)}\n",
        encoding="utf-8",
    )
