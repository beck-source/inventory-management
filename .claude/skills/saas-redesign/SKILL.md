---
name: saas-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface with a left vertical navigation sidebar (replacing the top nav bar), CSS-variable design tokens, consistent spacing, light/dark themes, and a polished professional look. Use when asked to modernize, restyle, or "SaaS-ify" a Vue 3 app's layout and navigation.
---

# SaaS Redesign for Vue 3

Turns a Vue 3 app with a top navigation bar into a SaaS-style app shell: collapsible left sidebar (mobile drawer on small screens), design tokens, inline SVG icons, dark mode, and consistent spacing. The skill is generic: it discovers the target app first, then applies the design system below.

## Rules that always apply

- **Delegate `.vue` work.** If the project's CLAUDE.md requires a Vue specialist (this repo does: ANY time you create or significantly modify a `.vue` file, delegate to the `vue-expert` subagent), do that. Give the subagent the discovery notes and the relevant reference files. Run `code-reviewer` afterwards.
- **No new dependencies.** Icons are inline SVG. Do not add icon or UI libraries. Do not edit `package-lock.json` or `.npmrc`.
- **Public repo hygiene.** Never write credentials, internal hostnames, or private registry URLs into files.
- **No emojis in the UI.** Honor any palette or design rules found in the project's CLAUDE.md; they override the defaults here.
- **No behavior changes.** Routing, data flow, filters, API calls, and i18n keys stay as they are. This is a presentation change.
- **Comment non-obvious logic** (collapse persistence, theme bootstrapping, focus handling).
- Keep `v-for` keys unique and stable (never the index).
- Do not commit or open a PR unless the user asks. Work on a branch, not `main`.

## Workflow

### 1. Discover (read-only)
Collect and summarize before changing anything:
- Router file and the full route list (paths, names, labels).
- `App.vue` shell: current top nav markup, where header actions live (language switcher, profile menu, notifications), and where global filters render.
- Global stylesheet(s) and existing CSS variables; hardcoded colors and spacing in use; shared classes (`.card`, `.badge`, tables, page headers).
- Shared components (header, filter bar, modals) and how i18n labels are resolved.
- Project CLAUDE.md design rules (palette, status colors, chart approach, forbidden elements).
- Build tooling and the dev URL for later verification.

### 2. Plan the mapping
Write a short mapping before coding:
- Each top-nav link becomes a sidebar item (same route, same i18n label key) with an icon name.
- Header actions move to the sidebar footer (profile, language, theme toggle) or a slim in-content top bar.
- Page-level filter bars become a sticky toolbar at the top of the content column.
- Decide the accent color from the existing palette so the brand does not shift.

### 3. Tokens first
Create the token stylesheet from [references/design-tokens.md](references/design-tokens.md) and import it once in the app entry (`main.js`). Then replace hardcoded hex values and ad hoc spacing in the global stylesheet with variables. Map existing colors to the nearest token so the first pass looks unchanged, then refine.

### 4. Build the shell
Follow [references/sidebar-layout.md](references/sidebar-layout.md) and [references/icons.md](references/icons.md):
- `Icon.vue` (inline SVG, `currentColor`), `AppSidebar.vue`, and composables `useSidebar` / `useTheme` (state persisted in `localStorage`, default theme from `prefers-color-scheme`).
- Restructure `App.vue` into a two-column grid: `var(--sidebar-w) 1fr`. Expanded 240px, collapsed rail 64px, drawer below 768px.
- Remove the old top nav styles once nothing references them.

### 5. Normalize views
Apply the checklist in [references/checklist.md](references/checklist.md) to every view: one page-header pattern, token-based card padding and grid gaps, consistent table density, status badges using the status tokens, loading/error states styled consistently. No magic numbers; use `--space-*`.

### 6. Verify
- Run the production build (`npm run build` in the client directory).
- Start the app and, using browser automation (Playwright MCP in this repo), capture each route at 1440px expanded, 1440px collapsed, and 390px with the drawer open and closed, in light and dark.
- Confirm: active item highlights on each route; Esc and backdrop close the drawer; keyboard tab order is sensible; focus is visible; no console errors; no horizontal scroll; filters, modals, and menus still work; text contrast is acceptable in both themes.
- Report what was verified and anything skipped.

## Output expectations
Summarize: files created, files modified, the nav mapping, any deviations from the defaults (and why), and verification results with any failures stated plainly.
