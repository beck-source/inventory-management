# Optimization checklist

Read the section for each axis you are analyzing. Each item says what to look for and why it matters, so you can judge borderline cases rather than pattern-match.

## 1. Render performance
- **Function calls in the template** (`{{ format(x) }}`, `v-if="isLow(item)"`) re-run on every render of that component. Fine for cheap formatting on a few nodes; costly inside a `v-for` or when it filters/sorts. Move to a `computed` that returns the prepared list.
- **Filtering/sorting inside `v-for`** (`v-for="i in items.filter(...)"`) recomputes each render. Hoist to a `computed`.
- **`v-for` keys**: missing key, or key = index, breaks DOM reuse when rows reorder or filter. Use a stable id (`sku`, `id`, `month`; see CLAUDE.md "Common Issues").
- **`v-if` on `v-for`** elements: Vue 3 evaluates `v-if` first, so the loop variable is not in scope. Filter in a computed instead.
- **Watchers**: a `watch` that only derives a value should be a `computed`. `deep: true` on large arrays walks the whole structure on every mutation; watch a narrower getter. Several watchers that each trigger the same API call usually mean one watcher over a combined source (this app's four filters are the typical case) to avoid duplicate requests.
- **Large lists** (hundreds of rows): consider pagination or virtual scrolling; mention only if the data really is that big (check `server/data/*.json`).
- **Reactive overhead**: big read-only payloads in `ref`/`reactive` get deep proxies; `shallowRef` or `markRaw` helps when they are replaced wholesale and never mutated in place.
- **`v-show` vs `v-if`**: `v-if` for rarely-shown heavy subtrees (modals), `v-show` for frequent toggles. A modal that stays mounted with `is-open` props still renders and evaluates its template; mounting it with `v-if` avoids that.

## 2. Code reuse
- **Duplicated template blocks** across views (stat cards, table shells, empty/loading states, page headers). Recommend one presentational component with props/slots. Name the target file and its props.
- **Near-identical modals** (`*DetailModal.vue`): same overlay, header, close button, escape handling. Suggest a `BaseModal` with a default slot plus header/footer slots.
- **Duplicated logic in `setup()`**: same fetch + loading + error pattern, same filter plumbing, same formatting. Suggest a composable in `client/src/composables/` (existing: `useFilters`, `useI18n`, `useAuth`) or a helper in `client/src/utils/` (existing: `currency.js`). Check these first; recommend reuse of what exists before proposing something new.
- **Duplicated CSS** across scoped blocks: candidates for the shared tokens/styles in `client/src/styles/`.
- Do not recommend abstraction for something that appears only twice and differs in behavior; say "watch for a third use" instead. A wrong abstraction costs more than duplication.

## 3. Structure and reactivity
- **Size**: files over ~400 lines, or a template over ~250, usually hold 2-3 extractable sections. Propose the split points by section heading/comment, not by line number alone.
- **Props drilling** through 2+ levels: suggest `provide/inject` or a composable holding the shared state.
- **Derived state stored in a `ref`** and kept in sync by hand: should be `computed`.
- **Mutating props**, or `emit` events that are undeclared (add `emits`).
- **Cleanup**: `addEventListener`, `setInterval`, observers added in `onMounted` need a matching `onUnmounted`.
- **API style consistency**: this repo mixes `<script setup>` (newer components) with `export default { setup() }` (older views). Note it once as a migration option; do not make it a top finding.
- Remember reactivity convention from CLAUDE.md: raw data in refs, derived data in computed properties.

## 4. Bundle size
- **Eager route imports**: every view imported statically in the router (see `client/src/main.js`) lands in the initial bundle. `component: () => import('./views/X.vue')` splits per route. Biggest win for the largest views.
- **Heavy components used conditionally** (modals): `defineAsyncComponent`.
- **Imports**: whole-library imports (`import _ from 'lodash'`), or a library used for one trivial function. Check `client/package.json`.
- Charts here are custom SVG, so no chart library to flag.

## Prioritizing
Rank each finding by impact (user-visible speed or maintenance cost removed) over effort (files touched, risk). Lead with high-impact/low-effort. Drop findings you cannot tie to a concrete file and line; a short list the user trusts beats a long one they skim.
