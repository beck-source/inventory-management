---
name: redesign-saas-ui
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface with a vertical left sidebar instead of a top nav bar, a consistent spacing scale, and a polished professional look. Use when asked to restyle, modernize, or re-layout a Vue 3 app's shell, navigation, or visual design.
---

# Redesign a Vue 3 App into a Modern SaaS UI

Turn a top-nav Vue 3 app into a SaaS-style shell: fixed left sidebar, slim top bar, a design-token system, and consistent spacing and components. This is a visual and layout change only. Routes, data fetching, state, i18n keys, and business logic must not change.

## Ground rules

1. **Read the project's CLAUDE.md files first** and obey them. In this repo that means: delegate any creation or significant edit of a `.vue` file to the `vue-expert` subagent, keep the slate/gray palette with green/blue/yellow/red status colors, use no emojis in the UI, and never commit credentials or private registry URLs.
2. **No new dependencies.** Use plain CSS custom properties and inline SVG icons. Do not add a UI framework or icon package.
3. **Do not change behavior.** Keep route paths, `router-link` targets, props, emits, API calls, and i18n keys. Move or restyle markup; do not rewrite logic.
4. **Keep every user-facing string in i18n.** If the app has `t()`, any new label (collapse button, section titles) goes into every locale file.
5. **Work in small verified steps** and run the build after each phase.

## Phase 1: Discover

Before editing, find and note:
- The shell component (usually `App.vue`): header/nav markup, global styles, and what wraps `<router-view />`.
- Every route and its nav label (router file, e.g. `main.js` or `router/index.js`).
- Other items in the top bar (language switcher, profile menu, filter bar, notifications) so each gets a new home.
- Existing global classes reused by views (`.card`, `.stat-card`, `.page-header`, `.table-container`, status badges) and hardcoded colors, spacings, and font sizes in views.
- Whether the app is single-file-global-CSS or uses scoped styles. Respect whichever it is.

## Phase 2: Design tokens

Create the token layer first (see `references/tokens.css` for a ready template) and load it once from the shell. Define:
- **Spacing scale** on a 4px base: `--space-1` 4, `--space-2` 8, `--space-3` 12, `--space-4` 16, `--space-5` 20, `--space-6` 24, `--space-8` 32, `--space-10` 40, `--space-12` 48. Use only these values for padding, margin, and gap.
- **Color tokens** mapped from the project's existing palette (surface, surface-muted, border, text, text-muted, accent, plus success/info/warning/danger). Keep brand colors from the project; do not invent a new palette.
- **Radius** (`--radius-sm` 6, `--radius-md` 8, `--radius-lg` 12), **shadows** (one subtle `--shadow-sm`, one `--shadow-md`), **type scale** (12, 13, 14, 16, 20, 24), and **layout** (`--sidebar-width` 248px, `--sidebar-width-collapsed` 72px, `--topbar-height` 56px, `--content-max` 1280px).
- A single focus style: `:focus-visible` 2px accent outline with 2px offset.

Then replace hardcoded values in the shell and shared classes with tokens. Do this in views only where it is a straightforward swap.

## Phase 3: App shell

Target structure:

```
.app-shell            display:grid; grid-template-columns: var(--sidebar-width) 1fr
├─ <aside class="sidebar">      sticky, full height, own scroll
│   ├─ brand block (logo/name + subtitle)
│   ├─ <nav> grouped links with icons
│   └─ footer (profile menu, language switcher)
└─ .app-main
    ├─ <header class="topbar">  page-level controls (filter bar, actions)
    └─ <main class="content">   max-width var(--content-max), padding var(--space-8)
        └─ <router-view />
```

### Sidebar spec
- Width `--sidebar-width`, `position: sticky; top: 0; height: 100vh`, `overflow-y: auto`, a right border instead of a heavy shadow. Dark slate background with light text, or white with a border, whichever fits the existing palette; keep contrast at least 4.5:1.
- Links are 40px tall, `--space-3` horizontal padding, `--radius-md`, 20px inline SVG icon (stroke 1.75, `currentColor`) plus label, `gap: var(--space-3)`.
- States: hover = subtle surface tint; active (`router-link-exact-active` or the existing `$route.path` check) = tinted background plus accent text and a 3px accent bar on the left edge; focus-visible = the shared focus outline.
- Group links under small uppercase section labels only if the app has more than about six routes. Keep the existing order of items.
- Put the profile menu and language switcher at the bottom of the sidebar. Their dropdowns must open upward or sideways and not be clipped by `overflow`.
- Optional collapse to icons only (`--sidebar-width-collapsed`), persisted in `localStorage`; labels get `title`/tooltips when collapsed. Skip if it risks the scope.
- Icons: author small inline SVGs in a single `components/icons/` module or inline in the sidebar component. Map by route (dashboard, box, receipt, wallet, trending-up, refresh, bar-chart). Mark them `aria-hidden="true"`.

### Top bar
- 56px, sticky, white, bottom border. Holds the page filter bar and any page-level actions. Remove the old top nav entirely, including its CSS and the `.nav-container` / `.nav-tabs` rules, so no dead styles remain.

### Responsive
- At 1024px and below, collapse to the icon-only sidebar. At 768px and below, hide the sidebar behind a hamburger button in the top bar and show it as an overlay drawer with a backdrop, closing on route change and on Escape. Content padding drops to `--space-4`.

## Phase 4: Shared components and polish

Restyle the global component classes so every view inherits the look without per-view edits:
- **Page header**: 24px/600 title, 14px muted description, `--space-6` below.
- **Cards**: white surface, 1px border, `--radius-lg`, `--shadow-sm`, padding `--space-6`, card header with a bottom border; no hover lift on non-interactive cards.
- **Stat cards**: uppercase 12px muted label, 28px/600 value, status color only on the value or a small indicator.
- **Tables**: sticky muted header row, 12px uppercase headers, 48px rows, zebra-free with a hover row tint, right-aligned numerics with `font-variant-numeric: tabular-nums`.
- **Buttons**: one primary (accent), one secondary (border), one danger; 36px height, `--radius-md`, visible disabled and loading states.
- **Inputs/selects/sliders**: 36px height, border, focus ring from the token.
- **Badges**: pill, 12px, tinted background with matching text for success/info/warning/danger.
- **Modals**: backdrop blur-free dim overlay, `--radius-lg`, `--shadow-md`, `--space-6` padding, header/footer separation.
- **Empty, loading, and error states**: centered muted text with `--space-12` padding, consistent across views.
- Smooth, short transitions (120-160ms) on background/color/border only. Respect `prefers-reduced-motion`.

## Phase 5: Sweep the views

Search each view for hardcoded `padding`, `margin`, `gap`, `font-size`, hex colors, and one-off radii, and swap them for tokens. Fix any layout that assumed the full-width top-nav page (for example `width: 100vw`, `max-width` containers that now double up, or fixed offsets from the old header height). Keep `v-for` keys unique and stable.

## Verification checklist

- `npm run build` in the client succeeds with no new warnings.
- The dev server renders every route with the sidebar; the active link matches the current route, including after a direct page load.
- No horizontal scroll at 1440, 1024, and 390px widths; the drawer opens and closes on mobile.
- Keyboard: Tab reaches every sidebar link, profile menu, and language switcher in order, focus is always visible, Escape closes the drawer and dropdowns.
- Language switch still works and no label is hardcoded.
- The old top-nav markup and CSS are gone (`grep -n "top-nav\|nav-tabs\|nav-container"` returns nothing).
- If a browser tool (Playwright MCP) is available, take screenshots of each route; otherwise say plainly that visual review was not done.

## Report back

Summarize: files changed, tokens introduced, what moved where in the shell, anything intentionally left unchanged, and any visual issues you could not verify.
