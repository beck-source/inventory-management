#!/usr/bin/env python3
"""Summarize the colors, font sizes and spacing values used in a Vue project's styles.

Usage: python audit_styles.py <src-dir> [--top N]

Counts hard-coded values in <style> blocks of .vue files and in .css files. A long tail of
values used once or twice is the inconsistency a redesign should collapse onto a token scale.
Read-only: it never modifies files.
"""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

STYLE_BLOCK = re.compile(r"<style[^>]*>(.*?)</style>", re.S | re.I)
HEX = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
FONT_SIZE = re.compile(r"font-size\s*:\s*([^;}\n]+)")
SPACING = re.compile(r"(?:padding|margin|gap|row-gap|column-gap)(?:-(?:top|right|bottom|left))?\s*:\s*([^;}\n]+)")
RADIUS = re.compile(r"border-radius\s*:\s*([^;}\n]+)")
LENGTH = re.compile(r"-?\d*\.?\d+(?:px|rem|em)\b|\b0\b")


def style_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix == ".vue":
        return "\n".join(STYLE_BLOCK.findall(text))
    return text


def report(title: str, counter: Counter, top: int) -> None:
    total = sum(counter.values())
    print(f"\n{title}: {len(counter)} distinct, {total} uses")
    for value, n in counter.most_common(top):
        print(f"  {n:4d}  {value}")
    rare = sum(1 for n in counter.values() if n <= 2)
    if counter:
        print(f"  ({rare} values used 2 times or fewer)")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("--top", type=int, default=12)
    args = ap.parse_args()

    if not args.src.is_dir():
        print(f"not a directory: {args.src}", file=sys.stderr)
        return 1

    files = [p for p in args.src.rglob("*") if p.suffix in {".vue", ".css"} and "node_modules" not in p.parts]
    colors, sizes, spaces, radii = Counter(), Counter(), Counter(), Counter()
    for f in files:
        css = style_text(f)
        colors.update(c.lower() for c in HEX.findall(css))
        sizes.update(v.strip() for v in FONT_SIZE.findall(css))
        radii.update(v.strip() for v in RADIUS.findall(css))
        for decl in SPACING.findall(css):
            spaces.update(LENGTH.findall(decl))

    print(f"Scanned {len(files)} files under {args.src}")
    report("Colors", colors, args.top)
    report("Font sizes", sizes, args.top)
    report("Spacing lengths (padding/margin/gap)", spaces, args.top)
    report("Border radii", radii, args.top)
    return 0


if __name__ == "__main__":
    sys.exit(main())
