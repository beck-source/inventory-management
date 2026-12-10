# Vue 3 optimization patterns

What to look for, how to tell if it matters, and what to recommend. Sections:
1. Reactivity
2. Render-time work
3. List rendering
4. Component size and splitting
5. Reuse: composables, utils, shared components, shared styles
6. Async/data loading

---

## 1. Reactivity

**Watcher that only derives state.** `watch(a, () => { b.value = f(a.value) })` - `b` should be `computed(() => f(a.value))`. Computeds are lazy, cached and can't drift out of sync.

**Watcher that refetches on filter change.** Fine and expected (this is how views react to `useFilters`). Check it isn't *also* triggered by `onMounted` causing a double fetch, and that rapid filter changes can't apply stale responses out of order (suggest a request token or `AbortController`).

**`deep: true` on large objects/arrays.** Deep watchers traverse the whole structure on every change. Prefer watching a specific getter (`() => filters.warehouse`) or the array reference if the code replaces it.

**Large read-only data in `ref`.** `ref(bigArray)` makes every nested object reactive (deep proxies). If the data is replaced wholesale after fetching and never mutated in place, `shallowRef` avoids proxy overhead. Only recommend for genuinely large arrays (hundreds+ of objects) and confirm no in-place mutation (`.push`, `item.x = ...`) depends on deep reactivity.

**Destructuring reactive objects / props.** `const { x } = reactive(...)` or `const { item } = props` loses reactivity (unless Vue 3.5 reactive props destructure is in use). Use `toRefs`/`toRef` or access via `props.item`.

**Computed with side effects or mutation.** `computed(() => list.value.sort(...))` mutates the source in place (`.sort()`/`.reverse()` mutate). Recommend `[...list.value].sort(...)` or `toSorted`. This is a correctness bug as well as a performance one - rank it high.

## 2. Render-time work

Template expressions re-run on every render of the component.

**When a function call in the template matters:**
- It does real work: filters/sorts/reduces a collection, constructs `new Intl.NumberFormat`/`Date` parsing, string-builds large output.
- It is called with the same args in several places (e.g. `getChangeClass(...)` and `getChangeValue(...)` on the same row) - compute once.
- It's the source of a `v-for` (`v-for="x in getItems('a').slice(0,5)"`) - recomputed every render; make it a `computed`.

**When it doesn't:** a lookup or formatter on a primitive, over a small list. Mention it under "Not worth changing" if the script flagged it.

**Recommended fix - row view-models:** a `computed` that maps raw rows to display-ready objects once:

```js
// Precompute display fields once per data change instead of per render per row
const rows = computed(() => orders.value.map(o => ({
  ...o,
  dateLabel: formatDate(o.order_date),
  statusClass: getOrderStatusClass(o.status),
})))
```

**Long inline expressions** (>80 chars, ternaries, template literals with math): move to a computed or a named helper - it's a readability win even when performance is fine.

**`Intl` formatters**: creating `new Intl.NumberFormat(...)` inside a function called per row is surprisingly expensive; hoist the formatter to module scope (keyed by locale/currency if those vary).

**`:style` with computed numbers per item** (bar heights etc.) is fine for SVG/bar charts; only flag if the value computation itself is heavy (e.g. calls `Math.max(...list)` per bar - hoist the max into a computed).

## 3. List rendering

- **Missing key / index key**: severity depends on whether the list can reorder/filter/insert or rows hold state (inputs, expanded toggles, transitions). Recommend a stable data key (`sku`, `id`, `order_number`, `month`).
- **`v-if` with `v-for` on one element**: in Vue 3 `v-if` evaluates first and can't see the loop variable - often a bug. Filter in a computed, or move `v-if` to a wrapping `<template>`.
- **Nested `v-for` doing lookups** (`find` in inner loop) is O(n*m); build a `Map` in a computed.
- **Very long lists** (hundreds+ rows rendered at once): suggest pagination or virtual scrolling only if the data really can be that large.
- **Static subtrees**: big static SVG icons repeated per row - `v-once` or extract into a tiny icon component.

## 4. Component size and splitting

Rough signals (not rules): template >200 lines, script >300 lines, more than ~8 computeds covering unrelated concerns, several independent panels/cards in one file.

Recommend splitting along **independent data boundaries**: a panel that takes props and emits events and owns its own computeds. Splitting also narrows re-render scope - a child only re-renders when its props change - so a large view with one frequently-changing piece benefits doubly.

Name the proposed children and list which state/computeds move into each, e.g. `Dashboard.vue -> KpiCards.vue (summary, revenueGoal), CategoryChart.vue (categoryData, maxCategoryValue), TopProductsTable.vue (topProducts)`.

**`setup()` vs `<script setup>`**: `<script setup>` is less boilerplate (no return object) and compiles slightly more efficiently. Worth noting as a Low-impact maintainability item when you're already proposing to touch a file; not worth a standalone migration finding for every file.

## 5. Reuse

The script's cross-file section is the starting point. For each group, decide what kind of shared thing it should become:

| What repeats | Becomes |
|---|---|
| Pure function (formatting, status->class mapping, translation tables) | `client/src/utils/<name>.js` export. If it needs reactive state (current locale, currency) it belongs in a composable instead. |
| Function + reactive state + lifecycle (dropdown open/close/blur handling, fetch-on-filter-change, loading/error refs) | `client/src/composables/useX.js` |
| Same markup shell with different content (modal overlay/header/close button/footer) | Base component with slots: `<BaseModal :open title @close><template #footer>...` |
| Same markup + same logic (badges, stat cards, data tables with the same header shape) | Small presentational component with props |
| Same CSS rules in several scoped style blocks | Shared stylesheet or global classes in `App.vue` - or they disappear automatically once the base component exists. Say which. |

**Same name, different bodies** (e.g. `formatDate` written 6 different ways) is worth reading closely: either it's one concept implemented inconsistently (a real bug risk - dates render differently on different pages; recommend one util with options) or genuinely different functions that should be renamed. Say which, with a short comparison.

Check existing `composables/` and `utils/` first - recommending a new `useCurrency` when `useI18n` already exposes currency formatting is a bad suggestion.

For a base component proposal, show the API (props, emits, slots) and one migrated call site; estimate lines removed.

## 6. Async/data loading

- Loading the same endpoint in parent and child, or in several sibling views on mount - suggest lifting the fetch or caching in a composable.
- Sequential `await`s for independent requests - `Promise.all`.
- No error/loading state handling, or `loading` never reset on error - a correctness finding.
- Listeners/intervals added in `onMounted` without cleanup in `onUnmounted` - memory leak.
