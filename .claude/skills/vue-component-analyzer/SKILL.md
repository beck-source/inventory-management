---
name: vue-component-analyzer
description: Analyze Vue 3 component structure and suggest performance and code-reuse optimizations, as a read-only prioritized report. Use whenever the user asks to review, audit, profile, refactor-plan, or "optimize" Vue components, views, or modals, asks why a page feels slow or re-renders too much, wants duplicated UI or logic found and extracted into shared components or composables, asks whether a component is too big, or wants lazy loading / bundle-size advice for the client. Trigger even if they only say "look for improvements in the frontend" or name a single .vue file.
---

# Vue Component Analyzer

Produce a prioritized, evidence-backed report of performance and reuse improvements for Vue 3 components. This skill only reads and reports; it does not edit code. Findings that cannot be tied to a file and line are noise, so every item must cite where it was seen.

## Scope

Resolve what to analyze from the request:
- A named file or component: analyze that file, but still scan the others to find duplication with it.
- "A page" or area: that view plus the components it imports.
- Unspecified: `client/src/views` and `client/src/components` (in this repo; otherwise the directory holding `*.vue`).

Axes: render performance, code reuse, structure and reactivity, bundle size. If the user names one, do that one well rather than all four thinly.

## Process

1. **Get metrics first.** Run the bundled script from the project root; it counts what a model would otherwise miscount and finds duplicated template blocks:
   ```bash
   python .claude/skills/vue-component-analyzer/scripts/vue_metrics.py client/src
   ```
   Treat its output as leads: regex heuristics produce false positives. Add `--json` for raw data.
2. **Read the hot spots.** Open the largest files, anything flagged (no key, index key, deep watchers, many template calls, duplicated blocks) and the files they share duplication with. Read enough to confirm each lead; discard those that do not hold up.
3. **Load the checklist.** Read `references/checklist.md` for the axes in scope. It explains why each pattern matters so you can judge edge cases.
4. **Check what already exists before proposing new code.** Look in `client/src/composables/` and `client/src/utils/` and the shared components; recommending a new `useX` that duplicates an existing one is a bad finding.
5. **Write the report** in the format below.

## Project conventions to respect

Take these from the repo's `CLAUDE.md` when present: unique `v-for` keys (never `index`), validate dates before `.getMonth()`, raw data in refs and derived data in computed, no emojis in UI, custom SVG charts (so no chart library to suggest). Any suggested `.vue` change that the user later wants applied must go through the `vue-expert` subagent in this project; mention that at the end instead of making edits yourself.

## Report format

Use this structure:

```markdown
# Vue component analysis: <scope>

## Summary
Two or three sentences: overall health and the single biggest opportunity.

## Findings
### 1. <Short title>  — impact: high|medium|low, effort: low|medium|high
- **Where:** `client/src/views/X.vue:120-140` (and others)
- **Problem:** what happens and why it costs something
- **Suggestion:** the concrete change (new file name and props, the computed to introduce, etc.), with a short code sketch only when it clarifies
(repeat, ordered by impact/effort: high-impact low-effort first)

## Not worth doing
Patterns you looked at and decided against (for example, an abstraction for two cases that differ), so the user does not re-investigate.

## Metrics
Compact table from the script for the files discussed.
```

Keep to roughly 5-10 findings. If the code is in good shape, say so plainly rather than inventing issues. State the limits of a static pass: nothing here was profiled in a browser, so performance claims are about likely cost, not measured cost. If the user wants measurement, suggest Vue devtools profiling or the Playwright tools.
