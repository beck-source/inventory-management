---
name: vue-saas-redesign
description: Redesign a Vue 3 app's shell and shared styling into a modern SaaS interface - vertical sidebar navigation on the left instead of a top nav bar, a consistent design-token system (spacing, color, type, radius, shadow), and a polished professional look. Use this skill whenever the user wants to modernize, restyle, polish, or "make professional" a Vue 3 UI, move navigation from a top bar to a left sidebar, add a dashboard-style layout, introduce a design system or CSS variables, or fix inconsistent spacing across views, even if they never say "SaaS" or "sidebar" explicitly.
---

# Vue 3 SaaS redesign

Turn an existing Vue 3 app into a modern SaaS-style interface: a left sidebar for navigation, one coherent set of design tokens, and shared components (cards, tables, buttons, badges, inputs, modals) that all look like they belong together.

The goal is a **visual and structural** change. Routes, props, emits, store/composable logic, API calls and i18n keys must keep working exactly as before. A redesign that quietly breaks behaviour is worse than no redesign, so protect behaviour first and beauty second.

## Defaults and when to deviate

Unless the user says otherwise:

- **Scope**: the app shell plus shared/global styles. Views keep their logic and structure; only touch a view's own styles when it hard-codes values that clash with the tokens (see "Views").
- **Look**: keep the app's existing palette and modernize it. Adopting a new brand palette is a bigger decision than the user usually expects from "make it modern". If the app has no palette, use the neutral slate scale in `references/design-tokens.md`.
- **Work on a branch** and do not commit unless asked, so the user can review the diff.

If the user asks for a larger scope (restyle every view and modal) or a specific reference style (Linear, Stripe), follow that, and still start with tokens and the shell, because everything else builds on them.

## Workflow

### 1. Audit before touching anything

Read enough to know how this particular app is built. Look for:

- The shell: usually `App.vue` (or a layout component) holding the header, nav, and `<router-view>`. Note what else lives in the header (language switcher, profile menu, notifications) and what sits between header and content (global filter bars, banners).
- The router (`router/index.js` or `main.js`): the list of routes is the sidebar's content, in the same order.
- How styling is done: global CSS in `App.vue` or `style.css`, scoped styles in each view, Tailwind, a component library (Element Plus, Vuetify, PrimeVue). A library or Tailwind changes the approach: use its theme/config for tokens instead of raw CSS variables.
- The existing palette, font, and any rules in project docs (`CLAUDE.md`, README). Project rules win over this skill: if it says "no emojis" or "custom SVG icons only" or names a subagent that must edit `.vue` files, follow that.
- How labels are produced (i18n `t()` calls). Sidebar labels must use the same keys, and longer translations (Japanese, German) must not break the layout.
- Which class names views depend on. Global classes such as `.card` or `.page-header` are a contract with every view: restyle them, never rename or remove them.

Write down a short inventory (shell file, nav items, global classes, cross-cutting widgets) before editing. It keeps the rest of the work mechanical.

### 2. Establish design tokens

Put tokens in one place the whole app already loads (the global stylesheet or an unscoped `<style>` in `App.vue`) as CSS custom properties on `:root`. See `references/design-tokens.md` for the full scale and for how to derive tokens from the app's current colors.

Principles that matter more than the exact numbers:

- **One spacing scale** on a 4px grid (4, 8, 12, 16, 24, 32, 48). Inconsistent spacing is the main thing that makes UIs look amateur, so every margin, padding and gap should come from the scale.
- **Few colors, used with intent**: one neutral ramp for surfaces, borders and text, one accent for primary actions and active states, and status colors (success, info, warning, danger) only for status.
- **Quiet depth**: 1px borders and very light shadows. Heavy shadows and gradients read as dated.
- **Readable type**: base 14px, a clear heading scale, tabular numbers for figures in tables and stat cards.

Map existing hard-coded values onto tokens rather than inventing a parallel palette. If the app uses `#3b82f6` for primary, `--color-primary` is `#3b82f6`.

### 3. Build the sidebar shell

Replace the top nav with a fixed left sidebar and a main column. See `references/sidebar-shell.md` for a complete, accessible reference implementation; adapt it to the app instead of pasting it blindly.

Layout:

- **Sidebar** (about 240px, full height, own scroll if needed): brand/logo at the top, the route links in the middle, secondary utilities (language switcher, profile menu) pinned at the bottom.
- **Main column**: a slim top bar for page-level controls (title context, global filters, actions), then the routed content in a padded container with a sensible max width.
- **Nav items**: icon plus label, clear hover, and an unmistakable active state (tinted background and accent text, optionally a left indicator). Use inline SVG icons unless the project already has an icon set; never emoji icons, which render inconsistently and look unprofessional.
- **Responsive**: below roughly 900px the sidebar becomes an off-canvas drawer opened from a menu button in the top bar, with a backdrop; it closes after navigation. Collapsing to an icon rail on mid-size screens is a nice extra, not a requirement.
- **Accessibility**: a `<nav aria-label="Main">` landmark, `aria-current="page"` on the active link (vue-router's `router-link-exact-active` does this for you), visible `:focus-visible` rings, keyboard-operable drawer that closes on Escape.

Keep the existing active-route logic and `t()` keys; only the markup and CSS around them change. Relocate cross-cutting widgets deliberately: language switcher and profile menu go to the sidebar footer (or the top bar's right side), and a global filter bar goes into the top bar or directly under it, so it is still visible on the views that use it.

### 4. Restyle the shared building blocks

Rewrite the global/shared classes and components using tokens, keeping their names: cards and stat cards, page headers, tables (header row, row hover, numeric alignment, comfortable row height), buttons (primary, secondary, danger, disabled, loading), badges, form controls (inputs, selects, range sliders), modals, loading and error states, empty states.

Consistency rules: every card uses the same radius, border and padding; every table uses the same header treatment; every interactive element has hover, focus and disabled states. Check the shared components in `components/` (modals, filter bars, menus) as well as global CSS, since they are shared across views.

### 5. Views

Do not rewrite view templates. Do scan each view's scoped styles for hard-coded hex colors, odd pixel spacing, and `100vh`/fixed-position assumptions that conflict with the new shell (for example a view that adds its own `padding-top` to clear the old fixed header). Fix those mechanically by swapping literals for tokens or removing the compensation. If many views need deeper work, say so in the summary instead of starting an unrequested redesign.

### 6. Verify, do not assume

Redesigns fail in ways a build will not catch (overlapping content, an unreachable nav item, a broken modal), so look at the result.

1. Build the client (`npm run build` or the project's equivalent) and fix errors.
2. Run the dev server and capture screenshots of **every route** at desktop (about 1440px) and mobile (about 390px) widths. `references/verification.md` has headless Chrome commands and a checklist.
3. Look at the screenshots yourself against the checklist: sidebar on the left and not overlapping content, active item highlighted, spacing consistent, tables not overflowing, mobile drawer working, no leftover top nav.
4. Confirm behaviour is intact: navigate the routes, use one interactive control per view (a filter, a modal), switch language if the app has one, check the browser console for errors.

### 7. Report

Summarize what changed (files, tokens introduced, shell structure), anything deliberately left alone (views with hard-coded styling, library-themed components), and what you could not verify. Keep it short; the diff holds the detail.

## Pitfalls

- Renaming or deleting global classes that views use. Restyle in place.
- Hard-coding the sidebar width in several places. Use one `--sidebar-width` token so main-content offset and drawer width stay in sync.
- `position: fixed` sidebar without offsetting the main column, or the reverse, leaving a gap.
- Using `100vh` for full height, which misbehaves with mobile browser chrome. Prefer `100dvh` with a `100vh` fallback.
- Sticky table headers or modals with z-indexes that now collide with the sidebar. Define a small z-index scale in tokens (sidebar, topbar, drawer, modal).
- Long translated labels wrapping or truncating in the sidebar. Allow wrapping to two lines or truncate with a `title` attribute, and test with the longest locale.
- Adding a component library or a CSS framework the project did not ask for. Plain CSS with variables is enough and carries no new dependency.
