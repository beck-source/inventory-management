---
name: vue-optimize
description: Analyze Vue 3 single-file components for performance problems, duplicated markup/logic, oversized or mixed-concern components, and bundle/loading issues, then produce a prioritized report of suggested optimizations (no files changed). Use whenever the user asks to review, audit, optimize, slim down, refactor, or find duplication in Vue components, views, or the client/src folder, asks why a Vue page is slow or re-rendering, or asks what should become a shared component or composable, even if they do not say "optimize".
---

# Vue component optimization review

Produce a prioritized, evidence-backed report on how to make Vue components faster and more reusable. This skill reports only; it never edits files, because refactors in this repo touch .vue files that must go through the `vue-expert` subagent and the user should pick which suggestions are worth doing.

## Scope

Use the path the user names. With no path, review `client/src` (views, components, composables, `main.js`). For a single file, still look at its siblings in `components/`, `composables/`, `utils/` so reuse suggestions point at things that exist.

## Workflow

1. **Get the numbers first.** Run the bundled scanner; it is cheap and tells you where to read:
   `python .claude/skills/vue-optimize/scripts/vue_stats.py <src_dir>`
   It outputs per-file section sizes, reactivity/template counters, `v-for` key problems, cross-file duplicated blocks (with first line numbers), static vs lazy route imports, and the existing reusable modules. Treat every figure as a lead, not a finding: a high `computed` count is fine, a 540-line `<style>` block that three files share is not.
2. **Read the flagged code.** Open the largest files and every location the scanner flags. A finding without a `file:line` you have actually read is a guess, so drop it.
3. **Check each lens** in `references/checklist.md` (performance, reuse, structure, loading). Read it once; it lists the patterns worth flagging, how to confirm each, and what is a false positive.
4. **Write the report** in the format below.

## Judgment rules

- Prefer a few high-impact findings over an exhaustive list. Rank by (user-visible impact or lines removed) divided by effort.
- Respect project conventions in CLAUDE.md: raw data in refs, derived data in computed, unique `v-for` keys (not index), no emojis in UI, custom SVG charts. Do not suggest adding a chart or UI library.
- Suggest reuse only when something is repeated at least three times or is clearly the same concept; two similar blocks are often better left alone. Name the target (`components/BaseModal.vue`, `composables/useX.js`) and what would be its props/slots or return value.
- Do not suggest micro-optimizations (`v-once` on trivial nodes, `shallowRef` on small arrays) without a reason tied to data size or render frequency. Say when something looks wasteful but is harmless at this data size (this app uses small in-memory mock data).
- Mention what is already done well in one line, so the user knows the review was balanced.

## Report format

Use exactly this structure:

```
# Vue optimization report: <scope>

## Summary
<2-4 sentences: overall health, the top 3 actions>

## Findings
### 1. <short title>  [Impact: high|medium|low] [Effort: S|M|L] [Category: performance|reuse|structure|loading]
- Where: `path/File.vue:line` (and other locations)
- Problem: <what is wrong and why it matters, with the evidence you observed>
- Suggestion: <concrete change; short code sketch when it clarifies>
- Risk: <what could break / what to verify>

(repeat, ordered by priority)

## Quick wins
<bullets of Effort S items>

## Looks fine
<one or two lines>
```

End by offering to implement chosen items (UI changes via `vue-expert`).
