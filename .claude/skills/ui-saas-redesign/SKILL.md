---
name: ui-saas-redesign
description: Redesign a Vue 3 app's UI into a modern SaaS-style interface with a vertical left sidebar instead of a top nav, consistent spacing, and a polished professional look. Use when asked to redesign, restyle, or modernize the UI, add a sidebar, convert a top navigation bar to a side navigation, or apply a SaaS layout to a Vue app.
---

# SaaS UI Redesign (Vue 3)

Converts a Vue 3 app with a horizontal top nav into a SaaS-style shell: a left sidebar for navigation, design tokens for spacing and color, and consistent page chrome. Work in phases. Finish and verify each phase before starting the next.

Templates and token values are in `references/`:
- `references/design-tokens.md`: spacing, type, radius, shadow, and color roles
- `references/sidebar-template.md`: sidebar markup, CSS, and the collapsed rail

## Hard Rules

- **Preserve behavior.** Do not change data loading, filters, routes, API calls, or store logic. This is a presentation change.
- **No new npm dependencies.** Icons are inline SVG. No icon library.
- **No emojis in the UI.** Use SVG icons or text.
- **Match the app's code style.** If views use `export default { setup() }`, keep that style. Do not convert to `<script setup>` as a side effect.
- **Every new user-visible string gets an i18n key** in both `client/src/locales/en.js` and `client/src/locales/ja.js`.
- **Delegate `.vue` edits to the vue-expert agent** when the project requires it (check the project's CLAUDE.md). If that agent cannot run (for example, the model is unavailable), say so and apply the edits directly, following the same patterns.
- **Comment non-obvious layout logic**, such as why a value is fixed, why an element sits outside a flex column, or why a dropdown opens in a particular direction.
- **Use the design tokens.** Do not add new hard-coded hex colors or off-scale spacing values.

## Phase 1: Audit (read-only)

Before editing anything, report:

1. Every nav link: its path, label source (i18n key or hard-coded text), and active-state logic.
2. Every header-level control: language switcher, profile menu, and anything else in the top bar.
3. Every sticky or fixed element and its offset. Search for `position: sticky`, `position: fixed`, `top:`, and `z-index`.
4. Every dropdown and where it opens. Search for `top: calc(100%`.
5. Global classes in the app's root stylesheet, and which views use them.
6. Hard-coded colors and spacing that repeat across files.

Give the user this list and wait for confirmation before Phase 2 if the scope is large.

## Phase 2: Design Tokens

- Add `:root` CSS variables to the app's global stylesheet (usually `App.vue`), following `references/design-tokens.md`.
- Map the existing hex values to color roles. Keep the current palette so the look carries over.
- Snap off-grid spacing (for example, `0.375rem`, `0.625rem`, `0.875rem`) to the 4px scale.
- Replace repeated values in shared classes first (`.card`, `.stat-card`, `.page-header`, tables, badges). Leave per-view values for Phase 6.

## Phase 3: Shell

- Replace the top-nav `<header>` with `<aside class="sidebar">`. Use the markup in `references/sidebar-template.md`.
- Keep the same `router-link` targets and `$route.path` active logic. Add `aria-current="page"` to the active link.
- Make the app root a two-column flex layout. The main column needs `min-width: 0` so wide tables scroll instead of pushing the sidebar.
- Remove any `top:` offset that was tied to the old nav height. A sticky filter bar becomes `top: 0` inside the main column.

## Phase 4: Footer Controls

- Move the profile menu and language switcher into the sidebar footer.
- Their dropdowns currently open downward (`top: calc(100% + 0.5rem)`). In a left sidebar, open them to the right (`left: calc(100% + 0.5rem)`, `bottom: 0`) so they are not clipped by the sidebar's scroll container.
- Confirm that `overflow` on the sidebar does not clip them.

## Phase 5: Icons

- Give each nav item a 20px inline SVG with `aria-hidden="true"`. The text label stays visible.
- Use `stroke="currentColor"` so icons follow the active and hover colors.
- Keep icon markup in the sidebar component, not scattered through views.

## Phase 6: Page Chrome and Per-Page Layouts

- Standardize `.page-header`, `.card`, `.card-header`, `.stat-card`, tables, badges, and buttons using tokens.
- Then go through each view one at a time. For each one, report the changes, verify it, and move on. Do not change data logic.
- Standard page structure: page header (title, description, optional actions) -> stats row -> content cards.

## Phase 7: Responsive

- Below 1024px, collapse the sidebar to the icon rail. Labels become tooltips (`title` attribute and `aria-label`).
- Add a toggle button for the rail if the user needs to expand it.
- Stack stat cards and two-column layouts to one column below 768px.
- These are the first media queries in most apps like this, so keep them in one block at the bottom of the global stylesheet, with a comment explaining the breakpoints.

## Phase 8: Accessibility and i18n

- Visible focus styles on links, buttons, and menu items (`:focus-visible` outline using the accent color).
- Check that the contrast of muted text (`#64748b` on white) meets 4.5:1 for body text. Darken if needed.
- Add i18n keys for any new labels, tooltips, and `aria-label` text in both locales.

## Phase 9: Verify

1. `npm run build` in the client directory passes.
2. Dev server loads every route. Check the active link on each.
3. Open every modal from the page that uses it. It must render above the sidebar.
4. Scroll a long table page. The sticky filter bar stays visible below the top edge.
5. Open the profile and language menus from the sidebar footer. Both must be fully visible.
6. Check widths of about 1280px (full sidebar) and about 800px (rail).
7. Switch the locale to `ja`. Check for missing keys (raw key names in the UI).
8. Run backend tests. Nothing on the server should change: `cd server && uv run python -m pytest ../tests/backend`.
9. Take snapshots or screenshots of each route if browser tooling is available. Otherwise say which checks were manual.

Report what was verified and what was not. Do not claim a check passed unless you ran it.
