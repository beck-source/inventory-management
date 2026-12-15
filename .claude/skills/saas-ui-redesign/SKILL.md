---
name: saas-ui-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface with a fixed vertical navigation sidebar on the left instead of a top nav bar, a consistent spacing scale, design tokens, and polished cards, tables, buttons, forms and modals. Use this skill whenever the user asks to modernize, restyle, refresh, or "make it look professional/SaaS/like a real product" for a Vue app, wants a sidebar or left navigation instead of a top navbar, asks for consistent spacing or a design system pass, or says the UI looks dated or inconsistent, even if they never say "SaaS" or "sidebar".
---

# SaaS UI Redesign (Vue 3)

Turn a Vue 3 app with a top navigation bar into a modern SaaS-style interface: a left sidebar, a clean content area, and one consistent visual language. The goal is a visual change only. Users trust a redesign when every feature still works exactly as before, so treat behavior as frozen.

## Ground rules

- **Behavior is frozen.** Change templates and styles only. Do not alter routes, API calls, store/composable logic, props, emitted events, or data shaping. If a template change needs a new wrapper element, keep existing `v-if`/`v-for`/`@click` bindings intact.
- **Apply this skill's design language.** Use the tokens in `assets/tokens.css` as the source of truth, even if the app already has its own palette. If the user names specific colors or a brand, those win over the defaults.
- **Follow project rules about delegation and tooling.** If the project's CLAUDE.md requires a specialist agent for `.vue` edits, delegate to it and pass this skill's guidance along.
- **Comment non-obvious CSS.** Explain the why for anything a reader would not guess: z-index layering, sticky offsets, a negative margin, a breakpoint choice.

## Workflow

### 1. Survey before touching anything

Read the app shell (usually `App.vue`), the router file, and 2-3 representative views. Note:

- Where the top nav lives and what it contains (links, language switcher, profile menu, user actions).
- Whether styles are global, scoped per component, or both. A global stylesheet in `App.vue` is common in small apps.
- Which components are shared (cards, modals, tables, filter bars) versus re-implemented per view. Shared ones get fixed once and pay off everywhere.
- Any existing icon approach. If there is none, use small inline SVGs; do not add an icon library unless the user agrees, since a new dependency is a bigger decision than a restyle.

### 2. Install design tokens

Copy the variables from `assets/tokens.css` into the app's global stylesheet (or a new `src/styles/tokens.css` imported once in `main.js`). Then replace hard-coded colors, paddings and radii with the variables as you touch each component. Tokens matter because they make the result consistent by construction: spacing, color and radius decisions are made once, not re-guessed per view.

Spacing uses a 4px base scale (`--space-1` through `--space-12`). Pick from the scale; never invent values like 13px or 22px. Mixed ad-hoc spacing is the number one reason an interface looks amateur.

### 3. Build the sidebar shell

Restructure the app shell into two regions:

```
<div class="app-shell">
  <aside class="sidebar">  brand, nav groups, footer (profile / language) </aside>
  <div class="app-main">
    <header class="topbar"> page title, global filters/actions </header>
    <main class="app-content"> <router-view /> </main>
  </div>
</div>
```

Guidelines:

- Sidebar is fixed, full height, 240px wide (`--sidebar-width`), with the brand at the top, nav items in the middle, and secondary controls (profile menu, language switcher) pinned to the bottom. Move existing top-nav controls here or into the slim top bar; do not delete any of them.
- Each nav item: icon + label, 40px tall, radius `--radius-md`. Active state uses the accent tint background and accent text color, driven by the existing `router-link` active class or the app's current active-route logic.
- Group nav items under small uppercase section labels when there are more than ~6 links.
- Content area: `margin-left` equal to the sidebar width, max content width around 1280px, page padding `--space-8` (smaller on narrow screens).
- Keep a slim top bar only if the app has page-level controls (filters, search). Otherwise drop it and let each view's title do the work.

### 4. Make the sidebar responsive

- At >= 1024px: sidebar always visible.
- Below 1024px: sidebar becomes an off-canvas drawer opened by a menu button in the top bar, with a backdrop that closes it, and it closes on route change. Use a single ref for open state; this is local UI state, not app logic.
- Optional: a collapsed icon-only mode (64px) at mid widths. Only add it if the nav has clear icons.

### 5. Restyle core components

Work through these in order, fixing shared components first. Details and exact values are in `references/components.md`; read it before restyling.

1. Page header (title, subtitle, actions)
2. Cards and stat tiles
3. Tables
4. Buttons and form controls
5. Badges and status pills
6. Modals and menus
7. Charts and empty/loading states (palette and spacing only; leave chart logic alone)

### 6. Verify

- Run the build (`npm run build` or the project equivalent) to catch template errors.
- Start the dev server and visually check every route at desktop and mobile widths. If browser tooling is available, take screenshots; otherwise tell the user exactly which pages you could not check.
- Check: no horizontal scroll, active nav item matches the current route, modals sit above the sidebar, keyboard focus is visible, text contrast is readable.
- Confirm behavior is unchanged: filters still filter, modals still open, language switching still works.

### 7. Report

Summarize what changed (shell, tokens, components), list any views you could not verify, and point out any places where the old design leaked through. Do not commit unless asked.

## Common pitfalls

- **Scoped styles fighting the new tokens.** Search for hard-coded hex colors and pixel paddings in each `<style scoped>` block and swap them for variables; otherwise views look half-redesigned.
- **Fixed heights from the old top bar.** Look for `calc(100vh - 64px)`, `margin-top`, or `position: sticky; top: 64px` tied to the old nav and update them.
- **z-index collisions.** Use the layered scale in `tokens.css` (`--z-sidebar`, `--z-topbar`, `--z-drawer`, `--z-modal`) so modals always cover the sidebar.
- **Over-decorating.** Polished means restrained: one accent color, subtle borders over heavy shadows, generous whitespace. Resist gradients and animations beyond short hover/focus transitions (120-180ms).
