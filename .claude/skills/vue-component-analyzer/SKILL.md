---
name: vue-component-analyzer
description: Analyze Vue 3 single-file components and produce a prioritized report of performance and code-reuse optimizations (reactivity misuse, render-time work, v-for keys, oversized components, duplicated templates/styles/helpers that should become shared components or composables). Use this whenever the user asks to review, audit, analyze, profile or "clean up" .vue files or the client/ frontend, asks why a view is slow or re-renders too much, asks what could be extracted or shared between components, or mentions duplication across modals/views - even if they don't say "analyze". Report only; it does not edit files.
---

# Vue Component Analyzer

Produce an evidence-backed report of where Vue components can be made faster or less repetitive. The user wants a list they can act on, ranked by payoff, with exact locations and a concrete sketch of each fix. They do not want the code changed by this skill: in this repo `.vue` edits go through the `vue-expert` agent, so the report is the hand-off document.

## Workflow

### 1. Decide the scope

- **Single component**: the user names one file (or one view). Deep pass on that file, but still check whether its helpers/markup already exist elsewhere, because "this duplicates X" is often the most useful finding.
- **Whole app / folder**: the user says "the frontend", "all components", "client/src", or doesn't name a file. Cross-component pass, focused on duplication and the worst offenders. Don't produce a per-file essay for 18 files; pick what matters.

### 2. Gather metrics with the script

Run from the repo root:

```bash
node .claude/skills/vue-component-analyzer/scripts/analyze.mjs <file-or-dir> [more...]
```

It parses SFCs with the project's own `@vue/compiler-sfc` (found by walking up to `client/node_modules`; pass `--root client` if it can't), and prints a markdown summary: block sizes and API style per file, `v-for` key problems, `v-if`+`v-for` on one element, function calls in render expressions (flagged separately when inside a loop), heavy `computed`s, and - when given more than one file - repeated template subtrees, identical CSS blocks, identical function bodies and same-named helpers across files. `--json` gives the raw data.

For a single-file request, still run it on the file **and** on `client/src` so you can see cross-file duplication involving that file.

The script finds candidates; it does not judge them. Every finding in your report must be confirmed by reading the actual code at the cited lines. Scripts produce false positives (e.g. a "call in v-for" that is a trivial string lookup on a 10-row list), and an unverified report costs the user more time than it saves.

### 3. Read and judge

Open the files the metrics point at. Read `references/patterns.md` for the catalogue of what to look for and the recommended fix for each - it covers reactivity, render cost, list rendering, component size/splitting, and reuse (composables, shared components, global styles).

Calibrate to reality. This app renders lists of tens to low hundreds of rows from in-memory mock data, so:
- A cheap formatter (`formatDate`, `toFixed`) called per row is **not** a performance problem by itself. It becomes one when the call is expensive (sorts/filters/creates `Intl` formatters per call), the list is large or unbounded, or the same derived value is recomputed in several places - then moving it into a `computed` that precomputes row view-models is worth it. Say which case applies.
- Index keys matter when the list can reorder, filter or have items inserted/removed, or rows hold local state/inputs; on a static display list they're low severity. Say which.
- Duplication is usually the bigger win in this codebase than micro-performance. Weight accordingly.

### 4. Write the report

Use this structure. Keep it tight - a finding is a claim, evidence, and a fix, not an essay.

```markdown
# Vue component analysis: <scope>

## Summary
<2-4 sentences: overall health, the 1-3 changes with the biggest payoff, rough effort.>

## Findings

### 1. <Short imperative title, e.g. "Extract a BaseModal component">
- **Category**: Reuse | Performance | Maintainability
- **Impact**: High | Medium | Low  ·  **Effort**: S | M | L
- **Where**: [File.vue:LINE](client/src/.../File.vue#LINE), ... (every location, as clickable links)
- **Why**: <what is wrong and what it costs - concrete: "same 40 lines of overlay/header CSS in 5 modals", "sorts 500 orders on every keystroke">
- **Fix**:
  <a short code sketch: the new composable/component signature and one call site, or the before/after of the computed. Enough for vue-expert to implement without guessing.>

### 2. ...

## Metrics
<the script's file table, trimmed to the files in scope>

## Not worth changing
<things the script flagged that you checked and decided to leave, one line each with the reason. This builds trust and saves the user re-checking.>

## Suggested order
<numbered list grouping findings into safe, independent steps, e.g. "1. shared utils (no UI change) 2. BaseModal 3. Dashboard split">
```

Order findings by impact/effort (high impact + small effort first). Number them so the user can say "do 1, 3 and 5".

### 5. Offer the hand-off

End with one line offering to pass chosen findings to the `vue-expert` agent for implementation. Don't start implementing.

## Repo conventions to respect in suggestions

From CLAUDE.md - suggestions that break these are wrong for this project:
- Vue 3 Composition API; raw data in `ref`s, derived data in `computed`.
- Unique `v-for` keys from data (`sku`, `id`, `month`), not index.
- Shared state/logic lives in `client/src/composables/` (`useFilters`, `useI18n`, `useAuth` exist - check them before proposing a new one; a duplicated helper may belong in an existing composable or in `client/src/utils/`).
- Global styles live in `client/src/App.vue`; design tokens are slate/gray (`#0f172a`, `#64748b`, `#e2e8f0`) with green/blue/yellow/red status colors. Charts are custom SVG, layout is CSS Grid. No emojis in UI.
- Comment non-obvious logic in proposed code.
