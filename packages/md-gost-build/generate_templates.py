"""Regenerate the bundled Word templates after changing the style definitions."""

from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from gost_core.profile import Profile

from gost_builder.native.word_styles import create_template, template_path


def generate(profile: Profile | None) -> None:
    """Use fixed ZIP timestamps to keep rebuilds reproducible."""
    buffer = BytesIO()
    create_template(profile).save(buffer)
    path = template_path(profile)
    path.parent.mkdir(exist_ok=True)
    with ZipFile(buffer) as source, ZipFile(path, "w") as target:
        for name in source.namelist():
            target.writestr(ZipInfo(name), source.read(name), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    generate(None)
    for variant in Profile:
        generate(variant)
