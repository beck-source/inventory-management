---
name: vue-component-analysis
description: Analyze Vue 3 component structure and suggest performance and code-reuse optimizations. Use when asked to review, audit, or optimize Vue components, find duplicated logic across views, or decide what to extract into a component or composable. Read-only: reports findings, does not edit files.
---

# Vue Component Analysis

Produces a ranked, evidence-backed report of performance problems and reuse opportunities in `.vue` files. It is **read-only**. It never edits components; the project rule is that significant `.vue` changes go to the `vue-expert` subagent, so the output of this skill is the brief you hand to it.

This is narrower than the `/optimize` command, which scans the whole codebase and edits it. Use this skill when the user wants analysis of Vue components specifically, or wants to review before changing anything.

## Workflow

### 1. Run the analyzer

```bash
node .claude/skills/vue-component-analysis/analyze.mjs [path ...] > /tmp/vue-analysis.json
```

- Default scope is `client/src`. Pass a file or directory to narrow it (for example `client/src/views/Orders.vue`).
- It prints JSON: `summary`, `duplicates` (helpers defined in several components), and `components` (metrics plus findings, worst first).
- No dependencies and no network. If `node` is missing, say so; do not guess the numbers by hand.

Read the JSON with a short script or `jq` rather than printing all of it, because on a large codebase it is long.

### 2. Verify each finding before reporting it

The analyzer is regex-based. It finds **candidates**, and it is wrong often enough that unverified output must not go in the report. For every finding you intend to report, open the cited lines and confirm:

| Rule | Confirm before reporting |
|---|---|
| `method-called-in-loop` | The method really scans a list or does non-trivial work. A cheap lookup per row is fine. |
| `v-for-index-key` | The list can be reordered, filtered, or edited. For a static list that is only displayed, index keys are harmless: say so, and rank it low. |
| `unused-return` | The binding is not used by a child component, a ref in the template, or a `<script>` consumer. A name only read through a computed is a nit, not a bug. |
| `unused-css` | The class is not applied dynamically (`:class` strings, template literals) or by a child component through `:deep()`. |
| `large-template` / `large-script` | Size is a symptom. Report it only when you can name a concrete seam to split along. |
| duplicates (`identical: true`) | Read each copy; identical text is a strong signal. |
| duplicates (`identical: false`) | The copies may differ on purpose. Diff them and say how they differ before recommending a merge. |

Drop findings you cannot confirm. Say how many you dropped.

### 3. Add what the script cannot see

Read the two or three largest or most-flagged components yourself and look for:

- **Reuse:** the same markup block in several views (stat cards, status badges, modal shells, table + empty-state), props that would turn a copy into a component, state or fetch logic repeated across views that fits a composable. Check `client/src/composables/` and `client/src/utils/` first so the suggestion extends an existing module, not a parallel one.
- **Performance:** work in `computed()` that could be cached and is not, `watch` on several sources that fires one fetch per change, large lists with no windowing, `v-if` chains that should be `v-show` for frequently toggled content, expensive work in the template.
- **Structure:** a component doing two jobs, props drilled through more than two levels, a mix of Options API and Composition API.

Follow the project conventions in `CLAUDE.md` and `client/CLAUDE.md`: Composition API, unique `v-for` keys, loading/error/data states, no emojis, slate palette. A suggestion that breaks them is not an improvement.

### 4. Report

Order by payoff, not by the order the analyzer printed. Use this shape:

```
## Summary
<components scanned, findings reported vs dropped as unconfirmed, one-line headline>

## Code reuse
1. <title>  (impact: high|medium|low, effort: S|M|L)
   Where: <file:line, file:line>
   Why: <what is duplicated or drifting, with the evidence>
   Suggest: <the specific extraction: name, location, signature>

## Performance
1. <same shape>

## Minor
<one line each: unused returns, dead CSS, console.log>

## Not confirmed / left out
<findings dropped and why, so the user can see the filter worked>
```

Rules for the report:
- Cite `file:line` for every claim.
- Give the concrete target (for example "move `formatDate` to `client/src/utils/date.js` and import it in the 6 components"), not "consider refactoring".
- Do not claim a speedup you did not measure. Say what the change avoids (a re-scan per render, a deep proxy), and call the gain "likely" unless profiled.
- Distinguish a bug from a preference. A drifted duplicate that produces different output for the same input is a bug; say so and rank it above style.
- If a finding is a behavior change (for example consolidating two `formatDate` variants that format differently), flag it so the user can decide which behavior wins.

### 5. Hand-off

End by offering the next step, and do not take it unasked:

- To apply changes, delegate each `.vue` edit to the `vue-expert` subagent with the relevant report item as its brief.
- After significant changes, `code-reviewer` can review them.
- Offer to check the result in the browser with the Playwright tools against `http://localhost:3000`.

## What the analyzer checks

Reuse: oversized template (over 100 lines) and script (over 150), repeated hand-written loading/error blocks, identical or drifted helper functions across components (`format*`, `get*`, `to*`, `parse*`, `translate*`).

Performance: list-scanning methods called per row, `v-for` without `:key` or keyed by index, `v-if` on the same element as `v-for`, nested array scans, watchers that trigger fetches, large `ref()` arrays that might be `shallowRef()`, `console.log` left in.

Hygiene: bindings returned from `setup()` but unused in the template, scoped CSS classes with no matching markup (`App.vue` and Vue transition classes are excluded).

It does not check accessibility, bundle size, runtime speed, or anything that needs the app running. For those, use the Playwright tools or build output.

## Known limits

- Regex parsing assumes the project's layout: Options-style `export default { setup() {...} }` with 4-space indentation inside `setup`. `<script setup>` files will get partial results; read them by hand.
- Helper duplication only looks at arrow functions named with the prefixes above.
- Findings are candidates. The verification step is part of the skill, not optional.
