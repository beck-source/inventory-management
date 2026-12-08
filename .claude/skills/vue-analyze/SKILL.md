---
name: vue-analyze
description: Analyze Vue 3 component structure and suggest performance and code-reuse optimizations (report only, no edits). Use whenever the user asks to review, audit, optimize, slim down, refactor, or find duplication in .vue files or components, asks why a view is slow or too big, or wants to know what could become a shared component or composable, even if they never say "analyze".
---

# Vue component analysis

Produces a prioritized, evidence-backed report on performance and reuse for the Vue 3 code in `client/src`. It does not edit anything. CLAUDE.md requires `vue-expert` for significant `.vue` edits, so the user picks which findings to apply and that agent does the work.

## Workflow

1. **Scope.** Use the files or directory the user names. With no target, analyze `client/src`.
2. **Gather metrics.** Run the bundled script from the repo root:
   ```bash
   python3 .claude/skills/vue-analyze/scripts/analyze_vue.py client/src/views client/src/components
   ```
   It prints JSON: per-component size and ref/computed counts, heuristic findings with line numbers, and `duplicates` (line runs shared across files). The checks are regex-based, so treat each hit as a lead, not a verdict. For example, `template-call` flags every function call in an interpolation, and many are cheap formatters.
3. **Verify leads by reading the code.** Open the flagged lines and the largest components. Drop false positives. Don't report a finding you haven't confirmed in the source.
4. **Look for what the script can't see** (see the checklists below). Large files and duplicated blocks are usually where the real wins are.
5. **Write the report** in the format below.

## Performance checklist

- **Derived state computed in the wrong place:** a `watch` that only sets another ref should be a `computed`. Template-side `.filter/.map/.reduce/.sort` and function calls re-run on every render. Move them into `computed`. This repo's rule is raw data in refs, derived data in computed.
- **Keys:** `v-for` without `:key`, or keyed by index. Use stable ids such as `sku` or `month`. This is a known issue in this repo (CLAUDE.md, Common Issues #1).
- **Over-reactivity:** large API payloads in `ref` when they are only replaced, never mutated in place. `shallowRef` avoids deep proxying.
- **Fetching:** independent awaits run in sequence instead of `Promise.all`. Refetches on every filter change with no cancellation or debounce. Duplicate calls to the same endpoint from sibling components.
- **Load cost:** modals and rarely used panels imported eagerly. `defineAsyncComponent` plus `v-if` keeps them out of the initial bundle. Heavy SVG charts redrawn from unrelated state changes.
- **Cleanup:** listeners or timers added without removal in `onUnmounted`.
- **Rendering:** `v-if` combined with `v-for` on one element. Very large lists with no pagination. `v-show` vs `v-if` used backwards for frequently toggled content.

## Reuse checklist

- **Duplicated markup:** the `duplicates` output groups files sharing identical blocks. The shared parts (overlay, header, close button, footer) usually become one base component with slots.
- **Duplicated logic:** the same fetch, filter, format or loading/error state pattern in several views becomes a composable in `client/src/composables/`. Pure helpers go in `client/src/utils/`.
- **Hand-written repeats:** long runs of `<option>` or table cells that a `v-for` over data would replace. Charts or stat cards drawn inline in several views become a component.
- **Duplicated CSS:** the same rules in several components' `<style>` blocks. This repo keeps shared styles in `App.vue`. Check before proposing a new location.
- **Size:** a component over about 500 lines, or one that mixes several concerns. Propose a split along natural seams, not an arbitrary cut.

Respect project conventions when proposing changes: Composition API, the design system in CLAUDE.md, no emojis in UI, and unique keys.

## Report format

Use this structure so reports are comparable across runs:

```
# Vue analysis: <scope>

## Summary
<2-3 sentences: overall health, the one or two highest-value changes>

## Findings
### 1. <title>  [Performance|Reuse] [High|Medium|Low impact] [Small|Medium|Large effort]
- Where: `path/File.vue:123` (and other occurrences)
- Problem: <what is wrong and why it matters, in one or two sentences>
- Suggestion: <concrete change, with a short code sketch if it helps>

## Not worth changing
<flagged items you verified and dismissed, one line each>
```

Order findings by impact divided by effort, highest first. Cap the list at the 8 or so that matter. A long list of nitpicks hides the important items. Close by asking which findings the user wants applied, and note that `vue-expert` will make the edits.
