"""Shared frame configuration and package constants."""

from gost_builder.frame.geometry import FIRST_FOOTER_TWIPS
from gost_builder.ooxml import RELATIONSHIPS_NAMESPACE, WORD_NAMESPACE

CT = "http://schemas.openxmlformats.org/package/2006/content-types"

PR = "http://schemas.openxmlformats.org/package/2006/relationships"

HEADER_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"

FOOTER_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"

PART_FIRST = "word/header_frame1.xml"  # large stamp, first page

PART_DEFAULT = "word/header_frame2.xml"  # small stamp, other pages

PART_FIRST_FOOTER = "word/footer_frame1.xml"

FRAME_PARTS = (
    (PART_FIRST, HEADER_CT, f"{RELATIONSHIPS_NAMESPACE}/header"),
    (PART_DEFAULT, HEADER_CT, f"{RELATIONSHIPS_NAMESPACE}/header"),
    (PART_FIRST_FOOTER, FOOTER_CT, f"{RELATIONSHIPS_NAMESPACE}/footer"),
)

FIRST_FOOTER = (
    f'<w:ftr xmlns:w="{WORD_NAMESPACE}"><w:p><w:pPr>'
    f'<w:spacing w:before="0" w:after="0" w:line="{FIRST_FOOTER_TWIPS}" w:lineRule="exact"/>'
    "</w:pPr></w:p></w:ftr>"
).encode()

STYLE_A3 = (
    f'<w:style xmlns:w="{WORD_NAMESPACE}" w:type="paragraph" w:styleId="a3">'
    '<w:name w:val="header"/><w:basedOn w:val="a"/><w:link w:val="a4"/>'
    '<w:uiPriority w:val="99"/>'
    '<w:pPr><w:tabs><w:tab w:val="center" w:pos="4153"/>'
    '<w:tab w:val="right" w:pos="8306"/></w:tabs></w:pPr></w:style>'
)

STYLE_AE = (
    f'<w:style xmlns:w="{WORD_NAMESPACE}" w:type="paragraph" w:customStyle="1" w:styleId="ae">'
    '<w:name w:val="Чертежный"/><w:pPr><w:jc w:val="both"/></w:pPr>'
    '<w:rPr><w:rFonts w:ascii="ISOCPEUR" w:hAnsi="ISOCPEUR"/><w:i/>'
    '<w:lang w:val="uk-UA"/></w:rPr></w:style>'
)

STAMP_NUMBER_ID = "GOSTStampNumber"
STYLE_STAMP_NUMBER = (
    f'<w:style xmlns:w="{WORD_NAMESPACE}" w:type="paragraph" w:customStyle="1" '
    f'w:styleId="{STAMP_NUMBER_ID}">'
    '<w:name w:val="Номер в штампе"/><w:basedOn w:val="ae"/>'
    '<w:rPr><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr></w:style>'
)

FRAME_STYLES = (STYLE_A3, STYLE_AE, STYLE_STAMP_NUMBER)
