"""The reference style functions are the single source of template content."""

from io import BytesIO
from zipfile import ZipFile

import pytest
from gost_core.profile import Profile

from gost_builder.native.word_styles import create_template, new_document, template_path


@pytest.mark.parametrize("profile", [None, *Profile])
def test_template_matches_reference(profile: Profile | None) -> None:
    buffer = BytesIO()
    create_template(profile).save(buffer)
    with ZipFile(buffer) as expected, ZipFile(template_path(profile)) as actual:
        assert actual.namelist() == expected.namelist()
        for name in expected.namelist():
            assert actual.read(name) == expected.read(name), name


def test_documents_do_not_share_mutable_state() -> None:
    first = new_document(None)
    first.add_paragraph("Отчёт")
    first.styles["Normal"].name = "Changed"
    second = new_document(None)
    assert not second.paragraphs
    assert "Normal" in second.styles
