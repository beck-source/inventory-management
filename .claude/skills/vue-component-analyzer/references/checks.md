# Check Details

Grep starters, what a true positive looks like, and the standard fix for each check in SKILL.md. Treat grep hits as leads: read the surrounding code before reporting.

## Performance

### P1 Index or missing key
- Find: `grep -rnE ':key="(i|idx|index)"' client/src` and `grep -rn 'v-for' client/src` (then check each has `:key`)
- True positive: list is filtered, sorted, or rows hold state or inputs.
- Likely false positive: a static list that never reorders. Mention it as low impact.
- Fix: key by a stable id (`item.sku`, `order.id`). If rows have no id, build a composite key from fields that are unique together.

### P2 / P3 Method calls and repeated derivations in templates
- Find: `grep -rnE '\{\{\s*[a-zA-Z]+\(' client/src/views`; also `:prop="fn(...)"` bindings.
- Skip: `t('...')` i18n calls and trivial formatters on a single value.
- True positive: the call filters or reduces an array (`getBacklogByPriority('high').length`).
- Fix:
  ```js
  // One pass, cached until backlog changes, instead of a filter per template call.
  const countsByPriority = computed(() =>
    backlog.value.reduce((acc, b) => ({ ...acc, [b.priority]: (acc[b.priority] || 0) + 1 }), {})
  )
  ```

### P4 `v-if` with `v-for`
- Find: lines containing both directives.
- Fix: filter in a `computed`, or move `v-if` to a wrapping `<template>`.

### P6 / P7 Eager heavy components and always-mounted modals
- Find: `grep -rn "import .*Modal" client/src`, and `v-show` on modal roots.
- Fix: `defineAsyncComponent(() => import('./X.vue'))`; mount modals with `v-if="open"`. Check that closing a modal should not need to keep its internal state.

### P8 Deep watchers
- Find: `grep -rn "deep: true" client/src`, `grep -rn "watch(" client/src`.
- Fix: watch a specific getter, or replace with `computed` when the watcher only derives data.

### P9 / P10 Network
- Find: `grep -rn "api\." client/src` and group by endpoint; look for the same endpoint called from a parent and its child, or `await` lines in sequence on independent calls.
- Fix: `const [a, b] = await Promise.all([api.getA(), api.getB()])`; hoist shared fetches to the parent or a composable.

### P11 Static data in deep reactivity
- Find: `ref(` or `reactive(` holding large constant arrays or lookup tables.
- Fix: `shallowRef`, `markRaw`, or a plain module constant when it never changes.

## Reuse

### R1 / R2 Duplicated markup and CSS
- Find CSS repeats: `grep -rn "modal-overlay" client/src/components` and compare the rule bodies; do the same for `.card`, `.badge`, `.status-*`, `table` rules.
- Method: pick one repeated selector, extract each file's rule body, and diff them. Report how many files share it and how many lines would be removed.
- Fix: shared component (markup + scoped CSS together) when the markup repeats; global stylesheet or CSS variables when only styling repeats.

### R3 / R4 Duplicated logic
- Find: repeated `loading`/`error` refs with try/catch/finally around `api.*`; repeated `toLocaleString`, `Intl.NumberFormat`, or status-to-class `switch` blocks.
- Fix: composables such as `useAsyncData(fetcher)` returning `{ data, loading, error, reload }`; utils such as `formatCurrency`, `statusClass`.
  ```js
  // Single place for loading/error handling so views stop re-implementing it.
  export function useAsyncData(fetcher) {
    const data = ref(null), loading = ref(false), error = ref(null)
    async function reload(...args) {
      loading.value = true; error.value = null
      try { data.value = (await fetcher(...args)).data }
      catch (e) { error.value = e }
      finally { loading.value = false }
    }
    return { data, loading, error, reload }
  }
  ```

### R5 Shared modal shell
- Find: modals whose template starts with the same overlay > container > header(close button) structure, and `keydown` Esc handlers.
- Fix: `BaseModal.vue` with `<slot>` for the body and a named `header`/`footer` slot; props: `open`, `title`; emits `close`. Handle Esc and overlay click once, inside it.
- Migrate one modal first, verify focus and close behavior, then the rest.

### R7 Repeated constants
- Find: the same hex colors, status strings, or threshold numbers in several files.
- Fix: a constants module for values, CSS variables for colors (reuse the project's design tokens if they exist; do not add a second token system).

### R8 Oversized components
- Method: list top-level sections of the template and the groups of refs/computeds in the script. Propose splits only along lines where a section has its own data and handlers.
- Report the proposed child names, their props and emits, and the lines each would take from the parent.

## Reporting hygiene

- Count before you claim: "repeated in 6 files, ~40 lines each" beats "heavily duplicated."
- Separate confirmed findings from suspicions. Suspicions go under "Needs profiling."
- Give the effort honestly. A shared modal shell touching six files is M, not S.
