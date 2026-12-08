#!/usr/bin/env python3
"""Static metrics for Vue 3 SFCs. Heuristic (regex based): output is a lead list for
Claude to verify by reading the code, not a verdict.

Usage: analyze_vue.py [paths...]   (files or dirs; default client/src)
Prints JSON: {"components": [...], "duplicates": [...]}
"""
import json, re, sys, hashlib
from collections import defaultdict
from pathlib import Path

def block(src, tag):
    m = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", src, re.S)
    return (m.group(1), src[:m.start(1)].count("\n") + 1) if m else ("", 1)

def line_of(text, offset, base):
    return base + text[:offset].count("\n")

def analyze(path):
    src = path.read_text()
    tpl, tpl_line = block(src, "template")
    script, sc_line = block(src, "script")
    style, _ = block(src, "style")
    f = []  # findings: (line, kind, detail)

    # v-for without a stable key (missing, or bound to the loop index)
    for m in re.finditer(r"<[\w-]+[^>]*\sv-for=\"\s*\(?([^\"]*?)\)?\s+in\s+[^\"]+\"[^>]*>", tpl, re.S):
        tag, ln = m.group(0), line_of(tpl, m.start(), tpl_line)
        vars_ = [v.strip() for v in m.group(1).split(",")]
        key = re.search(r":key=\"([^\"]+)\"", tag)
        if not key:
            f.append((ln, "v-for-no-key", "v-for without :key"))
        elif len(vars_) > 1 and key.group(1).strip() == vars_[-1]:
            f.append((ln, "v-for-index-key", f":key is the loop index ({vars_[-1]})"))

    # v-if with v-for on same element
    for m in re.finditer(r"<[\w-]+[^>]*\bv-for=[^>]*\bv-if=[^>]*>|<[\w-]+[^>]*\bv-if=[^>]*\bv-for=[^>]*>", tpl, re.S):
        f.append((line_of(tpl, m.start(), tpl_line), "v-if-with-v-for", "v-if and v-for on one element"))

    # function calls in template interpolations/bindings (re-run every render; computed would cache)
    for m in re.finditer(r"\{\{\s*([A-Za-z_]\w*)\(([^}]*)\)\s*\}\}", tpl):
        # skip cheap pure formatters/translators; they are noise, not render cost
        if not re.match(r"(t|\$t|format\w*|translate\w*)$", m.group(1)):
            f.append((line_of(tpl, m.start(), tpl_line), "template-call", f"{m.group(1)}() called in template"))

    # inline .filter/.map/.reduce/.sort in template
    for m in re.finditer(r"\.(filter|map|reduce|sort)\(", tpl):
        f.append((line_of(tpl, m.start(), tpl_line), "template-array-op", f".{m.group(1)}() in template expression"))

    # watchers: deep, immediate, or ones that just derive state (computed candidates)
    for m in re.finditer(r"\bwatch(?:Effect)?\(", script):
        seg = script[m.start(): m.start() + 400]
        ln = line_of(script, m.start(), sc_line)
        if "deep: true" in seg:
            f.append((ln, "deep-watch", "deep watcher"))
        else:
            f.append((ln, "watcher", "watcher: check whether a computed would do"))

    # reactive state: ref() holding big/derived data vs shallowRef
    n_refs = len(re.findall(r"\bref\(", script))
    n_computed = len(re.findall(r"\bcomputed\(", script))
    n_fetch = len(re.findall(r"\bawait\s+\w*(?:fetch|get)\w*\(", script))
    sequential_awaits = len(re.findall(r"^\s*(?:const\s+\w+\s*=\s*)?await\s", script, re.M))
    if sequential_awaits >= 3 and "Promise.all" not in script:
        f.append((sc_line, "sequential-awaits", f"{sequential_awaits} awaits, no Promise.all"))

    # onMounted/onUnmounted symmetry (listeners and timers leaking)
    adds = len(re.findall(r"addEventListener\(|setInterval\(", script))
    removes = len(re.findall(r"removeEventListener\(|clearInterval\(", script))
    if adds > removes:
        f.append((sc_line, "leak-risk", f"{adds} listeners/timers added, {removes} removed"))

    # hardcoded repeated <option> lists etc.
    opt = len(re.findall(r"<option\b", tpl))
    if opt >= 8:
        f.append((tpl_line, "repeated-markup", f"{opt} hand-written <option> elements; generate with v-for"))

    # non-lazy heavy children: static imports of modals only used under v-if
    for m in re.finditer(r"import\s+(\w+)\s+from\s+'(\.\./components/\w*(?:Modal)\w*\.vue)'", script):
        f.append((line_of(script, m.start(), sc_line), "eager-modal", f"{m.group(1)} statically imported; consider defineAsyncComponent"))

    return {
        "file": str(path),
        "lines": src.count("\n") + 1,
        "template_lines": tpl.count("\n"), "script_lines": script.count("\n"), "style_lines": style.count("\n"),
        "refs": n_refs, "computed": n_computed,
        "scoped_style": bool(re.search(r"<style[^>]*\bscoped\b", src)),
        "findings": [{"line": l, "kind": k, "detail": d} for l, k, d in sorted(f)],
    }

def duplicates(paths, min_lines=6):
    """Find identical normalized runs of >= min_lines lines shared by different files."""
    seen = defaultdict(set)
    for p in paths:
        lines = [re.sub(r"\s+", " ", l.strip()) for l in p.read_text().splitlines()]
        for i in range(len(lines) - min_lines + 1):
            win = lines[i:i + min_lines]
            if sum(len(x) > 3 for x in win) < min_lines:  # skip blank/brace-only runs
                continue
            seen[hashlib.md5("\n".join(win).encode()).hexdigest()].add((str(p), i + 1))
    out = {}
    for h, locs in seen.items():
        if len({f for f, _ in locs}) > 1:
            files = tuple(sorted({f for f, _ in locs}))
            out.setdefault(files, []).append(min(l for _, l in locs))
    return [{"files": list(k), "approx_blocks": len(v), "example_line": min(v)} for k, v in out.items()]

def main():
    targets = [Path(a) for a in sys.argv[1:]] or [Path("client/src")]
    files = []
    for t in targets:
        files += sorted(t.rglob("*.vue")) if t.is_dir() else [t]
    print(json.dumps({"components": [analyze(p) for p in files], "duplicates": duplicates(files)}, indent=2))

if __name__ == "__main__":
    main()
