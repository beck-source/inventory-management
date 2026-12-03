---
name: vue-component-analyzer
description: Analyze Vue 3 component structure and suggest performance and code-reuse optimizations. Use when asked to review, audit, or optimize Vue components or views, find duplicated markup/CSS/logic across components, spot render-performance problems, or decide what to extract into a shared component or composable. Read-only by default; it reports findings and does not edit code unless asked.
---

# Vue Component Analyzer

Reads Vue 3 single-file components, maps their structure, and reports ranked, evidence-backed suggestions for performance and code reuse. Work in phases and finish each before the next.

## Hard Rules

- **Read-only.** Report findings. Edit code only when the user asks to apply specific suggestions, and then delegate `.vue` edits to the `vue-expert` agent if the project's CLAUDE.md requires it.
- **Every finding cites evidence:** `file:line`, plus the snippet or the list of files that share the duplicate. No finding without a location.
- **Preserve behavior.** Never suggest a change that alters what the user sees, API calls, filters, or routes. If a suggestion has a behavior risk, say so.
- **Respect the project's style.** Check which API style the files use (`<script setup>` vs `export default { setup() }`) and keep suggestions in that style. Do not recommend a style migration as an "optimization."
- **Don't pad.** Skip a category that has no findings. Prefer 5 real findings over 20 speculative ones. Mark anything you could not confirm by reading the code as "needs profiling" instead of asserting it is slow.
- **Comment non-obvious logic** in any code you write as part of a suggestion.

## Phase 1: Scope and map

1. Determine scope: a file, a folder, or the whole `client/src`. Default to the whole `client/src` if none is given.
2. List every `.vue` file with its line count. Files over ~400 lines are split candidates.
3. For each component record: API style, props, emits, composables used, child components imported, and what it fetches (`api.*` calls).
4. Build a short parent -> child map so you know which components render inside which, and which are rendered in lists or modals.

Use Glob/Grep/Read. Grep for patterns first, then read only the flagged regions in full.

## Phase 2: Performance checks

Run each check, record hits with `file:line`. Details and fixes are in `references/checks.md`.

| ID | Check | Why it matters |
|----|-------|----------------|
| P1 | `v-for` keyed by index or missing `:key` | Wrong DOM reuse when the list reorders or filters; stale state in rows |
| P2 | Function calls in templates that derive data (`{{ getX('a').length }}`) | Re-runs every render; should be `computed` |
| P3 | Same derived value computed several times in one template | Repeated work; hoist to one `computed` |
| P4 | `v-if` and `v-for` on the same element | Evaluated per item; filter in a `computed` instead |
| P5 | Large lists (rough guide: 100+ rows) rendered fully | Consider pagination or virtual scrolling; confirm the real row count first |
| P6 | Heavy components imported eagerly (modals, big views, charts) | Candidates for `defineAsyncComponent` or lazy route imports |
| P7 | Modals mounted always with `v-show`, or heavy ones kept alive hidden | Use `v-if` so they mount on open |
| P8 | `watch` with `deep: true` on large objects, or watchers that could be `computed` | Unneeded traversal and extra reactivity cost |
| P9 | Multiple identical API calls from sibling components | Duplicate network work; hoist to the parent or a composable |
| P10 | Sequential `await`s of independent requests | Use `Promise.all` |
| P11 | Reactive wrapper around large static data | `shallowRef` / `markRaw` avoids deep proxying |
| P12 | Inline object/array literals or arrow functions passed as props in hot lists | Forces child re-render each parent render |

Only report P5, P6 and P11 when you can see the data size or import cost. Otherwise label them "needs profiling."

## Phase 3: Code-reuse checks

Details and extraction recipes are in `references/checks.md`.

| ID | Check | Typical extraction |
|----|-------|--------------------|
| R1 | Near-identical template blocks in 2+ files (stat cards, tables, badges, empty/loading/error states) | Shared component with props/slots |
| R2 | Same CSS block repeated across files (modal overlay, card, badge, table styles) | Shared component, or global stylesheet / CSS variables |
| R3 | Same script logic repeated (fetch + loading/error state, date or currency formatting, status-to-color mapping) | Composable in `composables/`, helper in `utils/` |
| R4 | Same filter-then-sort-then-aggregate pipeline in several views | Composable or util function |
| R5 | Modals sharing the same shell (overlay, close button, Esc handling, header) | One `BaseModal` with a default slot |
| R6 | Props passed through 2+ levels unchanged | Provide/inject or a composable |
| R7 | Hard-coded values repeated (colors, thresholds, status lists) | Constants module or design tokens |
| R8 | Component over ~400 lines doing several jobs | Split by responsibility; name the seams |

To confirm duplication, quote the matching lines from at least two files. Similarity by feel is not enough.

## Phase 4: Rank and report

Score each finding on **impact** (user-visible speed or lines removed), **effort** (S/M/L), and **risk** (low/med/high behavior risk). Order by impact over effort.

Use this report format:

```
## Summary
<2-3 sentences: scope scanned, headline findings, estimated payoff>

## Component map
<parent -> child tree, largest files flagged>

## Findings (ranked)
### 1. <title>  [Perf|Reuse]  impact: H/M/L  effort: S/M/L  risk: low/med/high
- Where: file:line (and every other file for duplicates)
- Problem: <what, in one or two sentences>
- Evidence: <short snippet or matching lines>
- Fix: <concrete change, with a short before/after if it helps>
- Verify: <how to confirm nothing regressed>

## Needs profiling
<suspected but unconfirmed items>

## Not flagged
<checks run that came back clean, one line>
```

End by asking which findings the user wants applied. Offer to apply low-risk ones first.

## Applying fixes (only when asked)

1. Apply one finding at a time; keep each change small enough to review.
2. For an extraction, create the shared piece, switch one consumer, verify, then switch the rest.
3. After edits, run the app or tests the project defines (see CLAUDE.md) and confirm the affected views still render and filter correctly. Say plainly if you could not run them.
4. Report what changed per finding, including any you skipped and why.
