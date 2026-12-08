#!/usr/bin/env python3
"""Structural metrics and cross-file duplication hints for Vue SFCs.

Usage: python vue_stats.py [src_dir] [--window N]

Prints one JSON document. These are leads for review, not verdicts: the
caller (Claude) should open the flagged files and confirm each finding.
Standard library only.
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
window = 6
if "--window" in sys.argv:
    window = int(sys.argv[sys.argv.index("--window") + 1])
    args = [a for a in args if a != str(window)]
src = Path(args[0] if args else "client/src")

SECTION = re.compile(r"^<(template|script|style)\b[^>]*>", re.M)
COUNTS = {
    "ref": r"\bref\(", "shallowRef": r"\bshallowRef\(", "reactive": r"\breactive\(",
    "computed": r"\bcomputed\(", "watch": r"\bwatch\(", "watchEffect": r"\bwatchEffect\(",
    "onMounted": r"\bonMounted\(", "fetch_calls": r"\bapi\.\w+\(|\bfetch\(",
    "v_for": r"\bv-for=", "v_if": r"\bv-if=", "v_show": r"\bv-show=",
    "inline_style": r"\bstyle=\"", "template_fn_calls": r"\{\{[^}]*\w\([^}]*\}\}",
    "props": r"defineProps", "emits": r"defineEmits",
}

def sections(text):
    """Split an SFC into {name: (start_line, body)} using top-level tags."""
    out, marks = {}, list(SECTION.finditer(text))
    for i, m in enumerate(marks):
        end = text.find(f"</{m.group(1)}>", m.end())
        end = len(text) if end < 0 else end
        out[m.group(1)] = (text.count("\n", 0, m.end()) + 1, text[m.end():end])
    return out

def norm(line):
    return re.sub(r"\s+", " ", line.strip())

files, windows = [], defaultdict(set)
for p in sorted(src.rglob("*.vue")):
    text = p.read_text(encoding="utf-8")
    secs = sections(text)
    info = {"file": str(p), "lines": text.count("\n") + 1,
            "section_lines": {k: v[1].count("\n") for k, v in secs.items()}}
    for k, pat in COUNTS.items():
        info[k] = len(re.findall(pat, text))
    # v-for without :key (also matches v-bind:key)
    tpl = secs.get("template", (0, ""))[1]
    info["v_for_without_key"] = sum(
        1 for m in re.finditer(r"<[^>]*\bv-for=[^>]*>", tpl)
        if not re.search(r"(:|v-bind:)key=", m.group(0)))
    info["v_for_index_key"] = len(re.findall(r":key=\"(?:i|idx|index)\"", tpl))
    # Hash windows of consecutive meaningful lines to find copy-paste across files.
    for name, (start, body) in secs.items():
        lines = [(start + i, norm(l)) for i, l in enumerate(body.split("\n"))]
        lines = [(n, l) for n, l in lines if len(l) > 12 and l not in ("</div>", "</template>")]
        for i in range(len(lines) - window + 1):
            key = hash(tuple(l for _, l in lines[i:i + window]))
            windows[(name, key)].add((str(p), lines[i][0]))
    files.append(info)

# Merge overlapping hits into per-file-pair duplicated ranges.
dups = defaultdict(list)
for (name, _), locs in windows.items():
    fs = {f for f, _ in locs}
    if len(fs) > 1:
        for f, n in sorted(locs):
            dups[(name, tuple(sorted(fs)))].append((f, n))
dup_report = []
for (name, fs), locs in dups.items():
    per_file = defaultdict(list)
    for f, n in locs:
        per_file[f].append(n)
    dup_report.append({
        "section": name, "files": list(fs),
        "approx_duplicated_windows": len(locs) // len(fs),
        "first_lines": {f: min(ns) for f, ns in per_file.items()}})
dup_report.sort(key=lambda d: -d["approx_duplicated_windows"])

router = []
for p in [*src.glob("main.js"), *src.glob("router*.js"), *src.glob("router/*.js")]:
    t = p.read_text(encoding="utf-8")
    router.append({
        "file": str(p),
        "static_view_imports": re.findall(r"^import\s+\w+\s+from\s+['\"][^'\"]*\.vue['\"]", t, re.M),
        "lazy_imports": len(re.findall(r"\(\s*\)\s*=>\s*import\(", t))})

print(json.dumps({"window_lines": window,
                  "files": sorted(files, key=lambda f: -f["lines"]),
                  "duplication": dup_report[:25], "router": router,
                  "reusable_modules": {d: sorted(x.name for x in (src / d).glob("*"))
                                       for d in ("components", "composables", "utils") if (src / d).is_dir()}},
                 indent=2))
