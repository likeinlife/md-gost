# AGENTS.md

Guidance for AI agents working in this repository.

## What this repo is

This experimental branch of **md-gost** builds GOST-styled Microsoft Word
`.docx` files directly in Python. The command, builder, linter, postlinter,
IDEF0 library, editor extensions and example documents live in this repository.

- **Document language:** Russian. Prose, captions, and labels in a document are Russian.
- **Source format:** the Markdown dialect documented in `packages/md-gost-build/README.md`.
- **Output:** one `.docx` per directory that contains a `book.toml` (Times New Roman
  14pt, 1.5 line spacing, margins 30/10/20/20mm, bordered tables).

A human-facing overview lives in `README.md` (Russian). Install steps for
the optional PlantUML and Graphviz tools live in `INSTALL.md`. Contributor checks live in
`CONTRIBUTING.md`. This file covers what an agent needs on top of them.

## Repository layout

```
.
├── README.md                  # repository overview (Russian, for humans)
├── INSTALL.md                 # optional PlantUML and Graphviz
├── CONTRIBUTING.md            # human contributor checks (Russian)
├── CLAUDE.md                  # one line: loads this file
├── AGENTS.md
├── examples/                  # buildable sample documents (see examples/README.md)
│   ├── markup/                # full markup showcase + golden-test fixture
│   ├── lab/                   # short report without DSTU profile
│   ├── course-paper/
│   ├── course-project/
│   └── vkr-bachelor/
├── .claude/skills/gost-doc/   # prose rules for writing chapters
├── .claude/skills/gost-config/ # book.toml and mdlint.toml options
├── .claude/skills/idef0/      # IDEF0 diagram rules for chapters
├── editors/                   # Zed and VS Code / Cursor extensions
└── packages/
    ├── md-gost/               # the only command: imports the other packages
    ├── md-gost-build/         # gost_builder (see its README.md)
    ├── md-gost-lint/          # gost_lint and the shared Markdown parser
    ├── md-gost-postlint/      # gost_docx_lint
    └── idef0/
```

Every directory holding a `book.toml` is an independently buildable document.
In this repository those directories live under `examples/`. Files not listed
in `chapters` are ignored by the build.

## Building

Pass the directory that contains the manifest:

```bash
md-gost build examples/markup/
```

The builder parses the listed chapters, runs the source checks, resolves
references and generates a fresh Word document with GOST styles. It renders
diagrams as PNG or SVG, post-processes the document, checks OOXML, merges
any supplied Word chapters and verifies ZIP integrity before replacing the
output. An error leaves the previous output intact.
`md-gost build --no-lint` skips the source rules only. Use it to check a build
in isolation. Parsing, reference resolution and OOXML checks still run.

Temporary files live under the document's ignored `.md-to-gost/` directory.

### Toolchain

- **Python** ≥ 3.11. Neither the builder nor the editor requires Pandoc or pypandoc.
- **PlantUML** only for PlantUML diagrams. Use a `plantuml` command or a
  `plantuml.jar` on PATH / `PLANTUML_JAR` (requires Java).
- **Graphviz** (`dot`) for diagrams PlantUML does not lay out itself.

Install steps for macOS and Windows live in the root `INSTALL.md`.
On Windows the builder also searches PATH for `plantuml.jar`. If it finds a
`.bat` or `.cmd` wrapper, it looks for a sibling jar and runs it with Java.

Install the command from the repository root with `uv tool install .`, or into
an existing virtual environment with `uv pip install .`. That install registers
one script, `md-gost`, plus the packages that script imports. For plots and
IDEF0 use `uv tool install '.[plots]'`. The full markup example also uses PlantUML.

`md-gost` does not reimplement the packages. It calls them:

- `lint`, `format`, `lsp` — `gost_lint` in `packages/md-gost-lint/`
- `build` — `gost_builder.pipeline.build` in `packages/md-gost-build/`
- `postlint` — `gost_docx_lint.check` in `packages/md-gost-postlint/`

The builder and source linter share `gost_lint.markdown.Document` objects in
one process. The postlinter runs separately via `gost_docx_lint/post_lint.py`.
The standalone source linter and postlinter use the standard library.
Typer lives only in `packages/md-gost/`.

`packages/md-gost/`, `packages/md-gost-lint/`, `packages/md-gost-build/` and `packages/idef0/`
each have their own `pyproject.toml`. Dependencies, ruff, pyrefly and pytest
settings live there, not in a repository-wide config. `packages/md-gost-postlint/`
has no manifest of its own; the root `pyproject.toml` maps it to `gost_docx_lint`.
Edit the manifest of the tool you are touching.

Every Python code change must pass Ruff, Pyrefly, and wemake-python-styleguide
(WPS) before it is considered finished. Ruff and WPS run through the root
`.pre-commit-config.yaml`; run `pre-commit run --files <changed-python-files>`
(or `pre-commit run --all-files`) to check them. Ruff is pinned at v0.16.8 and
the hooks run `ruff-check --fix` followed by `ruff-format`. Pyrefly is not part
of pre-commit: run `uvx pyrefly check` from the changed tool's directory
(`packages/md-gost/`, `packages/md-gost-lint/` or `packages/md-gost-build/`). WPS config
is that tool's `setup.cfg`; use it. Formatting width is the `line-length` in
its `pyproject.toml` (100). A tool that already has a `[tool.pyrefly]` block is
held to the `strict` preset with zero findings, so a missing annotation is a
regression rather than a backlog item.

Python under `examples/markup/` is document fixture code (listings and plots). Root
`ruff.toml` excludes that directory. Do not treat those files as tool source.

### The `book.toml` manifest

Chapter order lives in the document's `book.toml`, **not** in the directory structure.
Only files listed in `chapters` are built; any other `.md` is ignored. A new chapter
file must be added to that list or it silently will not appear. Full option list and
what each flag changes (TOC, frame, `profile` / `work_type`, `[front]`,
`mdlint.toml` cascade): the `gost-config` skill
(`.claude/skills/gost-config/SKILL.md`). Load it before creating or editing a
document manifest.

To add a document: create the directory, write the Markdown, add a `book.toml`
with `chapters` and `output`, then build. `examples/markup/` is the reference for markup.

## Authoring conventions

Sources, split by who enforces the rule:

- **Markup syntax** — diagrams, table markers, cross-references, bibliography,
  raster images, GOST frame, Word styles: `packages/md-gost-build/README.md`. This is the
  contract the build enforces; violating it aborts the build with a non-zero exit.
- **Document config** — `book.toml` and `mdlint.toml` options and what they
  change: the `gost-config` skill (`.claude/skills/gost-config/SKILL.md`).
- **Prose rules** — section structure, DSTU profile constraints (lists, units,
  appendices, notes, bibliography), cross-references, formulas and listings:
  the `gost-doc` skill (`.claude/skills/gost-doc/SKILL.md`). The build does not
  check the sense of the text, so a document that builds cleanly can still be
  wrong. Load the skill before writing or editing any `.md` listed in a
  `book.toml`.
- **IDEF0 diagrams** — arrow roles, decomposition limits, `.idef0` text and
  `idef0.Decomposition`: the `idef0` skill (`.claude/skills/idef0/SKILL.md`).
  Load it before creating or editing an IDEF0 diagram, a `.idef0` file, a
  `{.idef0}` block, or a Python module that draws one for a `book.toml`
  document. Chapter prose around the figure still follows `gost-doc`.

Do not restate these rules here — another copy is what this split removed.

`packages/md-gost-lint/` checks the mechanical part of both sets and runs as the first step
of every build. Run it directly while editing — it is instant and needs no venv:

```bash
md-gost lint examples/markup/          # a document directory, or a single .md
md-gost format examples/markup/
```

Errors block the build, warnings do not. The rule list is
`md-gost lint --list-rules`.

Severity lives in `mdlint.toml`, and those cascade: the root one sets the baseline,
a document's own — next to its `book.toml` — overrides it for that directory only.
A rule that is wrong for a given document is turned off in that document's config,
not in the root one and not worked around in the text. `examples/markup/` turns the prose
rules off because it demonstrates markup, not exposition; see the root `mdlint.toml`.

## Editing the pipeline

The builder package lives in `packages/md-gost-build/gost_builder/`.

- `pipeline.py` runs the build stages. `lint.py` loads the source model and diagnostics.
- `packages/md-gost-lint/gost_lint/markdown/` owns the shared blocks and inline AST.
  Keep syntax changes there and cover both editor positions and DOCX output.
- `render.py` calls `native/analysis.py` for object numbering and references.
  `native/writer.py` dispatches objects to the Word emitters. The math emitter
  supports a limited TeX subset and raises a build error for unsupported commands.
- `reference/` defines the Word styles. `postprocess/` applies formatting
  to the generated document, including table layout in `postprocess/tables/`.
- `frame/` owns the optional GOST frame, its settings and XML templates.

The tool is generic. When changing the pipeline, build `examples/markup/` and run the
package tests. `examples/markup/` is the fixture the golden test compares.

Tests run from the tool's own directory:

```bash
cd packages/md-gost       && uv run --group dev pytest
cd packages/md-gost-build && uv run --group dev --extra plots pytest  # golden + features
cd packages/md-gost-lint  && uv run --group dev pytest  # rules, CLI, config cascade, parser
```

Rule changes belong in `packages/md-gost-lint/gost_lint/rules/` plus a fixture in
`packages/md-gost-lint/tests/fixtures/`; the expected rule set in `test_rules.py` is exact,
so a new rule that fires on an old fixture must be reviewed, not silenced.

## Verifying changes

After a build, confirm:

- `md-gost lint examples/markup/` is clean, or every remaining warning is a conscious decision.
- The build of `examples/markup/` exits 0.
- Captions render as `Рисунок N` / `Таблица N` in sequential order.
- Prose citations resolve to bare numbers.

## Git

- `examples/markup/example.docx` is the committed sample of the demonstration document.
  Rebuild it when its sources change.
- Build caches (`.md-to-gost/`, `.venv/`) are gitignored; do not force-add them.
- Only commit when the user requests it.
