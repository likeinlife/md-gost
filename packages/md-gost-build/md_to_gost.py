"""CLI entry point for the md-to-gost document builder."""

import sys
from pathlib import Path

# Direct checkout runner. Installed builds already include the shared syntax package.
LINT = Path(__file__).resolve().parents[1] / "md-gost-lint"
sys.path.insert(0, str(LINT))

from gost_builder.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
