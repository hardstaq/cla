"""Checks of this repository, run by CI and by hand: python3 scripts/check.py

Fails if any file that git tracks or would add (untracked but not ignored) contains an em or en dash, if CLA.md
has no version line ("Version X.Y, dated YYYY-MM-DD"), if README.md has no "Version X.Y" or any of them differs from
the one in CLA.md, or if metadata (the cla-assistant signing form) is not valid JSON.
Standard library only.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DASHES = (chr(0x2013), chr(0x2014))  # en dash, em dash
CLA_VERSION = re.compile(r"^Version (\d+\.\d+), dated \d{4}-\d{2}-\d{2}$", re.MULTILINE)
README_VERSION = re.compile(r"\bVersion (\d+\.\d+)\b")


def files() -> list[Path]:
    """The files git tracks or would add (untracked but not ignored)."""
    out = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        check=True,
        capture_output=True,
    ).stdout
    return [ROOT / name for name in out.decode().split("\0") if name and (ROOT / name).is_file()]


def main() -> int:
    errors: list[str] = []

    for path in files():
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if any(dash in line for dash in DASHES):
                errors.append(f"{path.relative_to(ROOT)}:{number}: em or en dash")

    cla = CLA_VERSION.search((ROOT / "CLA.md").read_text(encoding="utf-8"))
    if cla is None:
        errors.append("CLA.md: no line 'Version X.Y, dated YYYY-MM-DD'")
    readme = README_VERSION.findall((ROOT / "README.md").read_text(encoding="utf-8"))
    if not readme:
        errors.append("README.md: no 'Version X.Y'")
    elif cla is not None:
        for version in readme:
            if version != cla.group(1):
                errors.append(f"README.md: Version {version}, but CLA.md is Version {cla.group(1)}")

    try:
        json.loads((ROOT / "metadata").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        errors.append(f"metadata: {error}")

    for error in errors:
        print(error, file=sys.stderr)
    if not errors:
        print("ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
