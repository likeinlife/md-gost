"""Render the manifest's chapters using Pandoc and the bundled Lua filter."""

import os
import subprocess
import sys
from pathlib import Path

from gost_builder.inserts.order import ChapterOrder
from gost_builder.manifest import Manifest
from gost_builder.plantuml_cmd import PlantUML
from gost_builder.profile import Profile
from gost_builder.reference.template import style_reference
from gost_builder.validation import Preflight

PACKAGE = Path(__file__).resolve().parent
GENERATED_IMAGES = (
    "diagram_*.puml",
    "diagram_*.png",
    "diagram_*.svg",
    "plot_*.py",
    "plot_*.idef0",
    "plot_*.png",
    "plot_*.svg",
)


def _image_directory(work: Path) -> Path:
    images = work / "img"
    images.mkdir(parents=True, exist_ok=True)
    for pattern in GENERATED_IMAGES:
        for generated in images.glob(pattern):
            generated.unlink()
    return images


def _reference(pandoc: str, work: Path, profile: Profile | None = None) -> Path:
    reference = work / "reference.docx"
    with reference.open("wb") as target:
        subprocess.run(
            [pandoc, "--print-default-data-file", "reference.docx"],
            stdout=target,
            check=True,
        )
    style_reference(reference, profile=profile)
    return reference


def _filter_environment(
    images: Path,
    manifest: Manifest,
    plantuml: PlantUML | None,
) -> dict[str, str]:
    environment = {
        **os.environ,
        "MD2GOST_IMG_DIR": str(images),
        "MD2GOST_NUMBER_SECTIONS": "1" if manifest.number_sections else "0",
        "MD2GOST_OBJECT_NUMBERING": manifest.object_numbering.value,
        "MD2GOST_IMAGE_FORMAT": "svg" if manifest.prefer_vector else "png",
        "MD2GOST_PYTHON": sys.executable,
        "MD2GOST_PLOT_RENDERER": str(PACKAGE / "plots.py"),
    }
    if manifest.profile is not None:
        environment["MD2GOST_PROFILE"] = manifest.profile.value
    if plantuml is not None:
        environment.update(plantuml.environment())
    return environment


def render(
    src: Path,
    manifest: Manifest,
    ready: Preflight,
    order: ChapterOrder,
    output: Path,
) -> None:
    """Render all Markdown chapters together, including markers for interior inserts."""
    work = output.parent if order.sources else src / ".md-to-gost"
    images = _image_directory(work)
    sys.stdout.write("==> Generating GOST reference template\n")
    reference = _reference(ready.pandoc, work, profile=manifest.profile)
    arguments = [
        ready.pandoc,
        "--from=markdown",
        "--to=docx",
        "--output",
        str(output),
        "--syntax-highlighting=none",
        "--lua-filter",
        str(PACKAGE / "filters" / "plantuml.lua"),
        "--reference-doc",
        str(reference),
    ]
    if manifest.toc:
        arguments.extend(
            ["--toc", f"--toc-depth={manifest.toc_depth}", "--metadata", "toc-title=Содержание"],
        )
    arguments.extend(map(str, order.inputs))
    sys.stdout.write("==> Running pandoc\n")
    subprocess.run(
        arguments,
        cwd=src,
        env=_filter_environment(images, manifest, ready.plantuml),
        check=True,
    )
