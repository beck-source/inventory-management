#!/usr/bin/env python3
"""Static metrics for Vue single-file components.

Usage: python vue_metrics.py <src-dir> [--json]

Gives the analyzer a deterministic first pass (sizes, v-for key hygiene,
watchers, eager route imports, duplicated blocks) so the model spends its
effort on judgment rather than counting. Heuristic regexes, not a parser:
every hit is a lead to confirm by reading the file, not a verdict.
"""
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

BLOCK_RE = lambda tag: re.compile(rf"<{tag}\b[^>]*>(.*?)</{tag}>", re.S)
VFOR_RE = re.compile(r"<[A-Za-z][\w-]*\b[^>]*\bv-for=\"[^\"]*\"[^>]*>", re.S)
KEY_RE = re.compile(r"(?::|v-bind:)key=\"([^\"]*)\"")
INDEX_RE = re.compile(r"\bv-for=\"\(\s*\w+\s*,\s*(\w+)\s*\)")
WINDOW = 4  # normalized template lines that count as "duplicated"; 4 surfaces the shared modal boilerplate here, 8 found nothing


def split_blocks(text):
    def grab(tag):
        m = BLOCK_RE(tag).search(text)
        return m.group(1) if m else ""
    return grab("template"), grab("script"), grab("style")


def api_style(text, script):
    if re.search(r"<script[^>]*\bsetup\b", text):
        return "script-setup"
    if re.search(r"\bsetup\s*\(", script):
        return "options+setup()"
    return "options" if "export default" in script else "none"


def vfor_issues(template):
    missing, index_keys = [], []
    for tag in VFOR_RE.findall(template):
        key = KEY_RE.search(tag)
        if not key:
            missing.append(tag.strip()[:90])
            continue
        idx = INDEX_RE.search(tag)
        if idx and key.group(1).strip() == idx.group(1):
            index_keys.append(tag.strip()[:90])
    return missing, index_keys


def normalized_lines(template):
    out = []
    for i, line in enumerate(template.splitlines(), 1):
        s = re.sub(r"\s+", " ", line.strip())
        if len(s) > 12:  # skip bare closing tags / punctuation
            out.append((i, s))
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv
    if not args:
        sys.exit(__doc__)
    root = Path(args[0])
    files = sorted(root.rglob("*.vue"))

    # Eagerly imported .vue files in main.js / router files: lazy-load candidates.
    eager = set()
    for entry in list(root.glob("main.js")) + list(root.glob("router*")) + list(root.glob("router/*")):
        for m in re.finditer(r"^import\s+(\w+)\s+from\s+'([^']+\.vue)'", entry.read_text(), re.M):
            eager.add(Path(m.group(2)).name)

    report, windows = [], defaultdict(set)
    for f in files:
        text = f.read_text()
        tpl, script, style = split_blocks(text)
        missing, index_keys = vfor_issues(tpl)
        rel = str(f.relative_to(root))
        report.append({
            "file": rel,
            "lines": text.count("\n") + 1,
            "template_lines": tpl.count("\n"),
            "script_lines": script.count("\n"),
            "style_lines": style.count("\n"),
            "api": api_style(text, script),
            "v_for": len(VFOR_RE.findall(tpl)),
            "v_for_missing_key": missing,
            "v_for_index_key": index_keys,
            "watchers": len(re.findall(r"\bwatch(?:Effect)?\s*\(", script)),
            "deep_watchers": len(re.findall(r"deep\s*:\s*true", script)),
            "computed": len(re.findall(r"\bcomputed\s*\(", script)),
            "template_calls": len(re.findall(r"\{\{[^}]*\w\([^}]*\}\}", tpl)),
            "eager_route_import": f.name in eager,
        })
        lines = normalized_lines(tpl)
        for i in range(len(lines) - WINDOW + 1):
            chunk = "\n".join(s for _, s in lines[i:i + WINDOW])
            windows[hashlib.md5(chunk.encode()).hexdigest()].add((rel, lines[i][0]))

    # Keep only windows that appear in 2+ distinct files, then merge by file pair.
    dupes = defaultdict(list)
    for hits in windows.values():
        by_file = {}
        for rel, line in sorted(hits):
            by_file.setdefault(rel, line)
        if len(by_file) > 1:
            dupes[tuple(sorted(by_file))].append(min(by_file.values()))
    duplicates = [
        {"files": list(k), "approx_duplicate_windows": len(v), "first_line_hint": min(v)}
        for k, v in sorted(dupes.items(), key=lambda kv: -len(kv[1]))
    ][:15]

    result = {"files": report, "duplicated_template_blocks": duplicates}
    if as_json:
        print(json.dumps(result, indent=2))
        return
    print("| file | lines | api | v-for | no key | idx key | watch | deep | computed | calls in tpl | eager |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in sorted(report, key=lambda r: -r["lines"]):
        print(f"| {r['file']} | {r['lines']} | {r['api']} | {r['v_for']} | {len(r['v_for_missing_key'])} | "
              f"{len(r['v_for_index_key'])} | {r['watchers']} | {r['deep_watchers']} | {r['computed']} | "
              f"{r['template_calls']} | {'yes' if r['eager_route_import'] else ''} |")
    print(f"\nDuplicated template windows ({WINDOW}+ identical lines across files):")
    for d in duplicates or [{"files": ["none"], "approx_duplicate_windows": 0, "first_line_hint": 0}]:
        print(f"- {' <-> '.join(d['files'])}: ~{d['approx_duplicate_windows']} windows")


if __name__ == "__main__":
    main()
