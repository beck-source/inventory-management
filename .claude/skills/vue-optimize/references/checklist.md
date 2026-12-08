# Review checklist

For every pattern: confirm in the code before reporting, and note the false positives.

## Performance (reactivity and rendering)
- **Function calls in templates** (`{{ format(x) }}`, `:class="getClass(i)"` inside `v-for`) rerun on every render. Flag when inside loops or on frequently changing state; suggest a computed that maps the list once. Not an issue for one-off top-level calls.
- **`watch` that only derives a value** from other refs: replace with `computed`. Genuine side effects (fetching on filter change) are fine; check the watch is not also fired by `immediate` plus `onMounted`, causing a double fetch.
- **Duplicate or sequential API calls** in `onMounted`: independent requests awaited one after another can use `Promise.all`; the same request made by parent and child can be hoisted.
- **Filter changes that refetch everything** or recompute large lists without memoization via computed.
- **`v-for`**: missing `:key`, `:key="index"` on lists that reorder/filter, `v-if` on the same element as `v-for` (filter in a computed instead).
- **`v-if` vs `v-show`**: `v-if` on expensive subtrees toggled often, or `v-show` on heavy rarely-shown content.
- **Large reactive data that is never mutated deeply** (big API result arrays): `shallowRef` can avoid deep proxying. Only worth flagging when data is large.
- **Heavy work in computed** (sorting/aggregating inside each recompute of an unrelated dependency): split computeds so dependencies are narrow.
- **Inline objects/arrays/handlers as props** causing child rerenders (`:options="{...}"`).
- **Missing cleanup**: listeners, timers, intervals added in `onMounted` without `onUnmounted`.

## Reuse (duplication)
- Use the scanner's `duplication` list: shared `<style>` blocks between modals and views are the most common and cheapest win (shared base component or a global stylesheet class).
- Repeated modal shells (overlay, header, close button, escape handling) -> one base component with slots.
- Same fetch + loading + error state in several views -> composable returning `{ data, loading, error, reload }`.
- Same formatting/aggregation helpers defined in several scripts -> move to `utils/` (check `utils/currency.js` and `composables/` first and point to existing code before proposing new).
- Repeated card/table/stat-tile markup -> small presentational component with props.
- Do not merge things that only look alike; say what differs.

## Structure
- SFCs over about 400 lines of script+template, or that mix data loading, aggregation, formatting and rendering. Propose a split along natural seams (chart sections, tables, modals), and say what each piece owns.
- Props/emit design: prop drilling through more than two levels (suggest provide/inject or a composable), child mutating parent state directly, missing `defineEmits`.
- Business logic in components that could be a pure function (easier to test).
- Dead code: unused refs, imports, components registered but not used in the template.

## Loading
- Routes imported statically in `main.js`/router: suggest `() => import('./views/X.vue')` for heavy or rarely visited views (Reports, Spending, Restocking). Keep the landing view static.
- Modals mounted always but shown rarely: `defineAsyncComponent` or `v-if` mount.
- Large dependencies imported for tiny use; images or data loaded eagerly.
