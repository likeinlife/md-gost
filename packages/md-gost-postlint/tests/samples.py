"""Create minimal Word packages without the builder or a Word library."""

from pathlib import Path
from zipfile import ZipFile

INVALID_DOCUMENT = 2
WORD = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
DRAWING = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
STYLES = (
    f'<w:styles xmlns:w="{WORD}">'
    '<w:style w:styleId="tab"><w:name w:val="GOSTTableCaption"/></w:style>'
    '<w:style w:styleId="listing"><w:name w:val="GOSTListingCaption"/></w:style>'
    '<w:style w:styleId="fig"><w:name w:val="GOSTImageCaption"/></w:style>'
    '<w:style w:styleId="legend"><w:name w:val="GOSTFigureLegend"/></w:style>'
    "</w:styles>"
)
PAGE = '<w:sectPr><w:pgSz w:h="1000"/><w:pgMar w:top="100" w:bottom="100"/></w:sectPr>'


def package(directory: Path, body: str, styles: str = STYLES) -> Path:
    path = directory / "документ.DOCX"
    document = (
        f'<w:document xmlns:w="{WORD}" xmlns:wp="{DRAWING}">'
        f"<w:body>{body}{PAGE}</w:body></w:document>"
    )
    with ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", document)
        archive.writestr("word/styles.xml", styles)
    return path


def caption(style: str, properties: str = "") -> str:
    return f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{properties}</w:pPr></w:p>'


def picture(height: str) -> str:
    return (
        "<w:p><w:pPr><w:keepNext/></w:pPr><w:r><w:drawing>"
        f'<wp:inline><wp:extent cy="{height}"/></wp:inline>'
        "</w:drawing></w:r></w:p>"
    )


def row(properties: str, paragraph: str = "<w:p/>") -> str:
    return f"<w:tr><w:trPr>{properties}</w:trPr><w:tc>{paragraph}</w:tc></w:tr>"
