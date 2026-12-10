---
name: saas-sidebar-redesign
description: Redesign a Vue 3 application's UI into a modern, polished SaaS-style interface — replaces a top navigation bar with a vertical sidebar on the left, introduces design tokens for consistent spacing, typography and color, and harmonizes cards, tables, buttons and page headers across every view. Use this skill whenever the user wants to modernize, restyle, refresh or "make professional" a Vue app's look, move navigation to a sidebar or side menu, fix inconsistent spacing or styling across Vue views, or make a Vue dashboard look like a SaaS product (Linear, Vercel, Stripe-style), even if they don't say "redesign" or "sidebar" explicitly.
---

# SaaS sidebar redesign for Vue 3

The goal is a visual refactor: the app should look like a coherent, modern SaaS product while behaving exactly as before. Every route, data call, filter, translation and interaction keeps working; only layout and styling change. Treat any behavior change as a bug.

The work runs in four phases: **audit → plan (wait for approval) → implement → verify**. The pause after the plan matters because visual choices are taste-dependent and expensive to undo once spread across many files.

## Phase 1 — Audit

Build an accurate picture before proposing anything. Look for:

1. **Project rules first.** Read `CLAUDE.md` files (root and client), `.claude/agents/`, and any design-system notes. Project rules override this skill's defaults: if the project fixes a palette, bans emojis, prescribes CSS Grid, or requires a specific subagent for `.vue` edits, follow that.
2. **App shell.** The root component (usually `src/App.vue`) and how navigation is rendered: the top nav markup, the list of `router-link`s, logo/brand, and utilities living in the header (language switcher, profile menu, notifications, global filter bar).
3. **Routing.** `src/main.js` / `src/router/*`: every route path, so none goes missing from the sidebar. Note routes that exist but are not linked, and links whose route is missing; report them rather than silently "fixing" them.
4. **Styling setup.** Where global styles live (often an unscoped `<style>` in `App.vue`, or `src/assets/*.css`), whether a CSS framework is used (Tailwind, Vuetify, PrimeVue…), and how much each view relies on global classes (`.card`, `.table`, `.badge`…) versus scoped styles.
5. **Inconsistencies.** Sample the views (`src/views/*.vue`) and shared components: hard-coded colors, ad hoc paddings/margins (e.g. `13px`, `1.15rem`), differing page-header patterns, different card radii or shadows. Count them roughly; this is what the token system will fix.
6. **i18n.** If labels go through a translation helper (`t('nav.x')`), new labels need keys in every locale file.

## Phase 2 — Plan, then stop

Present a short plan (aim for one screen) and wait for the user's go-ahead before editing. Include:

- **Shell layout**: sidebar width, what goes in it (brand, nav groups, user/profile at the bottom) and what moves to a slim top bar in the content area (page title, global filters, language switcher, actions).
- **Navigation map**: each route → sidebar label → icon, in order, with any grouping (e.g. "Operations", "Finance").
- **Design tokens**: the palette (derived from the project's existing colors when it has a design system), spacing scale, radii, shadows, type scale. See `references/design-system.md` for the default token set and how to adapt it.
- **Component harmonization**: which shared patterns get normalized (page header, cards, tables, buttons, badges, form controls, empty/loading states).
- **Responsive behavior**: how the sidebar collapses on narrow screens.
- **Risks and findings** from the audit (orphan routes, broken links, components relying on the old header height, etc.).
- **Files to touch**, grouped.

Also recommend doing the work on a dedicated git branch, and mention uncommitted changes if `git status` shows any, so the user can decide whether to commit them first.

## Phase 3 — Implement

Work in this order: each step builds on the previous one, and the app stays usable in between.

1. **Tokens.** Add CSS custom properties on `:root` in the global stylesheet (see the reference). Nothing visual changes yet.
2. **Shell.** Restructure the root component into `sidebar + main column` using CSS Grid. Keep every existing `router-link` and its target; move header utilities to their new home without changing their props or events. Use `router-link`'s built-in active classes, or the project's existing active-state logic, for the highlighted item; make the root route match exactly so it isn't always active.
3. **Responsive.** Below ~1024px the sidebar becomes an off-canvas drawer opened by a menu button in the top bar. It closes on route change and on Escape, and it has a backdrop. The toggle button needs an `aria-label` and `aria-expanded`.
4. **Global components.** Restyle the shared classes (cards, tables, buttons, badges, inputs) with tokens. Because views rely on these classes, this step does most of the harmonization in one place.
5. **Views.** Go through each view and replace hard-coded spacing and colors with tokens, and align page headers on one pattern. Keep edits stylistic: templates may gain wrapper classes, but script logic stays untouched.
6. **Icons.** Use small inline SVG icons (1.5px–2px stroke, 18–20px), stored in a tiny icon component or inline in the nav. Don't add an icon library dependency without asking, and never use emojis as icons.

If the project requires delegating `.vue` edits to a specific subagent, brief it with the approved plan, the token names and the file list, and review its diff afterwards.

### Guardrails

- Don't change API calls, stores/composables, route paths, props, emitted events or translation keys that already exist.
- Don't add dependencies (UI kits, icon packs, Tailwind) unless the user approved it in the plan.
- Don't delete features while restyling. A filter bar, language switcher or profile menu moves; it doesn't disappear.
- Keep text contrast at WCAG AA or better (body text on its background ≥ 4.5:1). Light slate text on white often fails, so check muted colors.
- Prefer editing shared styles over sprinkling overrides in every view; consistency comes from fewer, central rules.

## Phase 4 — Verify

1. Build the client (`npm run build` or the project's equivalent) and fix any compile errors.
2. With the dev server running, visit every route. Check that the sidebar item is highlighted correctly, the content renders, and modals and dropdowns still open above the layout (watch `z-index` and `position: sticky` that assumed the old header).
3. Check widths around 1440px, 1024px and 375px: the drawer opens and closes, nothing overflows horizontally, and tables scroll inside their container.
4. Check the keyboard: Tab reaches the menu button and every nav link, with a visible focus ring.
5. If browser automation (e.g. Playwright MCP) is available, take before/after screenshots of two or three key pages. Otherwise ask the user to look.
6. Run existing tests if there are any.

Finish with a short report: what changed (shell, tokens, components, views), what was verified and how, anything that could not be verified, and the audit findings left for the user to decide on.
