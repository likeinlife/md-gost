"""Check a Word document with python -m gost_docx_lint."""

import sys
from pathlib import Path

from gost_docx_lint import check

if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) != 1:
        sys.stderr.write("usage: md-gost postlint <document.docx>\n")
        sys.exit(2)
    sys.exit(check(Path(args[0])))
