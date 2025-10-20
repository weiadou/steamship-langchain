"""Build a distributable ZIP of the Chrome extension.

Usage:
  python build_zip.py --out dist/chrome-extension.zip

This will create a ZIP of the current folder excluding the `server/` directory
and common junk files. The ZIP can be attached to a GitHub Release; users can
then download, unzip locally, and load the folder via chrome://extensions
(Developer Mode -> Load unpacked).
"""
from __future__ import annotations

import argparse
import os
import zipfile
from pathlib import Path

EXCLUDE_DIRS = {"server", ".git", "__pycache__"}
EXCLUDE_FILES = {"Thumbs.db", ".DS_Store"}


def build_zip(root: Path, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in root.rglob("*"):
            rel = path.relative_to(root)

            # Exclusions
            if any(part in EXCLUDE_DIRS for part in rel.parts):
                continue
            if path.name in EXCLUDE_FILES:
                continue

            if path.is_file():
                zf.write(path, arcname=str(rel))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build Chrome extension ZIP")
    parser.add_argument("--out", type=str, default="dist/chrome-extension.zip")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    out = (root / args.out).resolve()
    build_zip(root, out)
    print(f"Wrote: {out}")
