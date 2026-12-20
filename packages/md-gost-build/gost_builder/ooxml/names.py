"""WordprocessingML namespaces and identifiers shared by document passes."""

WORD_NAMESPACE = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
RELATIONSHIPS_NAMESPACE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
APPENDIX_HEADER_ID = "rIdGostAppendixHeader"
WORD_TAG_PREFIX = f"{{{WORD_NAMESPACE}}}"

CT = "http://schemas.openxmlformats.org/package/2006/content-types"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
OVERRIDE_TAG = f"{{{CT}}}Override"
RELATIONSHIP_TAG = f"{{{PR}}}Relationship"


def word_tag(tag: str) -> str:
    """Expand a local WordprocessingML name."""
    return f"{WORD_TAG_PREFIX}{tag}"
