---
name: saas-redesign
description: Redesign the Factory Inventory Management UI (this repo's Vue 3 client) into a modern SaaS interface with a vertical left sidebar replacing the top nav bar, shared design tokens, consistent spacing, and a polished professional look. Use whenever the user asks to modernize, restyle, polish, or redesign this app's UI, move navigation to a sidebar or left menu, remove the top navbar, or unify spacing and styling across the views, even if they don't say "SaaS" or "sidebar".
---

# SaaS redesign of the Inventory Management client

Project-specific skill. It describes how to turn the current top-nav layout in `client/src/App.vue` into a left-sidebar SaaS shell, then align every view with a shared token system. Build the foundation (tokens, shell) first, then migrate views; doing it page by page first produces three slightly different grays and paddings.

## Current state (verify before editing, it may have changed)

- `client/src/App.vue`: `<header class="top-nav">` (70px, sticky, z-index 100) containing `.logo` (`nav.companyName` + `nav.subtitle`), `.nav-tabs` with 7 router-links, `<LanguageSwitcher />`, `<ProfileMenu />`. Then `<FilterBar />`, `<main class="main-content"><router-view/></main>`, `ProfileDetailsModal`, `TasksModal`. All global CSS is one unscoped `<style>` in this file, with hard-coded hex values (#0f172a, #64748b, #e2e8f0, bg #f8fafc).
- Routes (`client/src/main.js`): `/` Dashboard, `/inventory`, `/orders`, `/demand`, `/spending`, `/restocking`, `/reports`.
- i18n keys in `client/src/locales/{en,ja}.js` under `nav`: overview, inventory, orders, finance, demandForecast, restocking, companyName, subtitle. The Reports link is hard-coded as "Reports" with no key; add `nav.reports` to both locales while migrating.
- `FilterBar.vue` is `position: sticky; top: 70px; z-index: 90`. That 70px is the old nav height and will break.
- `LanguageSwitcher.vue` and `ProfileMenu.vue` open dropdowns at `top: calc(100% + 0.5rem)`, z-index 1000. Moved to the sidebar bottom they must open upward or sideways, otherwise they are clipped or run off-screen.
- Modals (`*DetailModal.vue`, `ProfileDetailsModal`, `TasksModal`) use z-index 2000, so they already sit above a sidebar; keep it that way.

## Rules

- **Any creation or significant modification of a `.vue` file MUST go through the `vue-expert` subagent** (CLAUDE.md). Give it the token list, the shell spec below, and the exact files it owns. Run independent files in parallel.
- Visual and structural change only: do not touch `api.js`, filters logic, routes, computed properties, or data flow.
- Palette stays slate/gray with green/blue/yellow/red status colors. No emojis in the UI. Charts remain custom SVG; layouts use CSS Grid.
- Icons are inline SVG (20px, stroke 1.75, `currentColor`). No icon library or CSS framework: the repo has none and a restyle is not the moment to add dependencies.
- Every label goes through `t()` and exists in both `en.js` and `ja.js`.
- Comment non-obvious CSS (the why), per CLAUDE.md.
- Repo is public: no credentials, internal hostnames, or registry URLs. Leave `client/.npmrc` alone.

## Steps

### 1. Tokens in `App.vue`
Add on `:root`, and use them for everything new or migrated:

```css
:root {
  --space-1: .25rem; --space-2: .5rem; --space-3: .75rem; --space-4: 1rem;
  --space-5: 1.5rem; --space-6: 2rem; --space-8: 3rem;       /* 4px-based scale */
  --color-bg: #f8fafc; --color-surface: #fff; --color-border: #e2e8f0;
  --color-text: #0f172a; --color-text-muted: #64748b;
  --color-sidebar-bg: #0f172a; --color-sidebar-text: #cbd5e1; --color-accent: #3b82f6;
  --radius-sm: 6px; --radius-md: 10px; --radius-lg: 14px;
  --shadow-sm: 0 1px 2px rgba(15,23,42,.06); --shadow-md: 0 4px 12px rgba(15,23,42,.08);
  --sidebar-width: 248px; --topbar-height: 64px;
}
```
Type scale: page title 1.5rem/700, section 1.125rem/600, body .875rem, caption .75rem muted.

### 2. Shell in `App.vue`
```
.app-shell  grid: var(--sidebar-width) 1fr; min-height: 100vh
  aside.sidebar  sticky top 0, height 100vh, overflow-y auto
    brand: nav.companyName / nav.subtitle
    <nav aria-label>: 7 router-links, each icon + t() label
    footer: ProfileMenu, LanguageSwitcher (events @show-profile-details / @show-tasks preserved)
  .shell-main  flex column, min-width: 0
    header.topbar  height var(--topbar-height): page title + hamburger (mobile)
    FilterBar
    main.main-content  padding var(--space-6), max-width 1600px
```
- `min-width: 0` on `.shell-main`, or wide tables and SVG charts cause horizontal scroll.
- Active link: keep the `$route.path` check, add `aria-current="page"`, style with tinted background plus a 3px accent bar.
- Hover and `:focus-visible` states on every interactive element.
- Below ~900px the sidebar becomes an off-canvas drawer toggled by the hamburger; below 640px content padding drops to `--space-4`.
- Update `FilterBar.vue` sticky `top` from `70px` to `var(--topbar-height)` (or `0` if the top bar is not sticky).
- Delete the old `.top-nav`, `.nav-container`, `.nav-tabs`, `.logo` rules rather than leaving dead CSS.

### 3. Shared primitives (in `App.vue`)
`.card`, `.page-header`, `.stat-grid`, buttons (primary/secondary/ghost), inputs, tables (sticky header, row hover, right-aligned numbers), status badges (tinted pill with text, not color alone), modal chrome. Views should consume these instead of redefining them in scoped styles.

### 4. Migrate views and components
Delegate to `vue-expert`, one batch per group, in parallel: `Dashboard`, `Inventory`, `Orders`, `Demand`, `Spending`, `Restocking`, `Reports`, then `FilterBar`, `ProfileMenu`, `LanguageSwitcher`, and the modals. Instruction: replace hard-coded px/rem/hex with tokens, wrap sections in `.card`, standardize page headers and grid gaps (`var(--space-5)`), keep script logic untouched, check loading/empty/error states, replace fixed `100vh` heights with `min-height`.

### 5. Verify
- `cd client && npm run build` passes.
- Start the app with the `start` skill and check all 7 routes at 1440px, ~800px, ~390px. Playwright MCP (`mcp__playwright__*`) is the required browser tool; if it is unavailable (it can fail to connect when `npx` is missing from PATH), say so plainly and ask the user to eyeball it instead of claiming visual verification.
- Check: no horizontal page scroll, sidebar fixed while content scrolls, active item matches the route, Japanese labels do not break the sidebar width, dropdowns not clipped, modals above the sidebar.
- `grep -rn "top-nav\|nav-tabs\|nav-container" client/src` returns nothing.
- Run the `test` skill if any script or template logic changed. Then consider the `code-reviewer` subagent on the diff.

## Report back
Files changed, tokens and primitives added, what was left alone on purpose, and exactly what was and was not verified in a browser.
