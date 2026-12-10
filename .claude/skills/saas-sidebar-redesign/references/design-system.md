# Default design system and layout skeleton

Read this during Phase 2 (to propose tokens) and Phase 3 (to implement them). These are defaults: when the project already has a palette or design rules, map them onto these token names instead of introducing new colors.

## Contents
1. Token set
2. Adapting tokens to an existing palette
3. App shell skeleton (template and CSS)
4. Shared component patterns

## 1. Token set

```css
:root {
  /* Neutrals (slate) */
  --color-bg: #f8fafc;          /* app background */
  --color-surface: #ffffff;     /* cards, sidebar, top bar */
  --color-surface-muted: #f1f5f9; /* table headers, hover */
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;
  --color-text: #0f172a;        /* headings, primary text */
  --color-text-secondary: #475569; /* body copy, labels; AA on white */
  --color-text-muted: #64748b;  /* meta text; AA on white at >= 14px */

  /* Accent (one hue only) */
  --color-accent: #2563eb;
  --color-accent-hover: #1d4ed8;
  --color-accent-soft: #eff6ff; /* active nav item, selected rows */

  /* Status */
  --color-success: #059669; --color-success-soft: #ecfdf5;
  --color-warning: #b45309; --color-warning-soft: #fffbeb;
  --color-danger:  #dc2626; --color-danger-soft:  #fef2f2;
  --color-info:    #2563eb; --color-info-soft:    #eff6ff;

  /* Spacing: 4px base. Use only these. */
  --space-1: 0.25rem;  /* 4  */
  --space-2: 0.5rem;   /* 8  */
  --space-3: 0.75rem;  /* 12 */
  --space-4: 1rem;     /* 16 */
  --space-5: 1.25rem;  /* 20 */
  --space-6: 1.5rem;   /* 24 */
  --space-8: 2rem;     /* 32 */
  --space-10: 2.5rem;  /* 40 */

  /* Radius, shadow */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);

  /* Typography */
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --text-xs: 0.75rem;   --text-sm: 0.875rem;  --text-base: 0.9375rem;
  --text-lg: 1.125rem;  --text-xl: 1.375rem;  --text-2xl: 1.75rem;

  /* Layout */
  --sidebar-width: 248px;
  --topbar-height: 60px;
  --content-max-width: 1440px;
}
```

Rhythm rules that make the result feel consistent:
- Inside a card, use `--space-5` or `--space-6` padding. Use `--space-6` between stacked cards and `--space-8` between page sections.
- The page padding is `--space-8` on desktop and `--space-4` on mobile.
- Every page uses the same header: title (`--text-2xl`, weight 600), an optional one-line description in `--color-text-secondary`, and actions aligned right.
- Use one radius per component family: cards `--radius-lg`, buttons and inputs `--radius-md`, badges full pill.
- Use borders for structure and shadows only for elevation (dropdowns, modals, the mobile drawer). Cards get a border plus at most `--shadow-sm`.

## 2. Adapting tokens to an existing palette

- Map each existing color to the closest token, and keep brand colors as `--color-accent`.
- If the project has several near-identical grays (`#64748b`, `#6b7280`, `#666`), collapse them into the two text tokens.
- If the project declares status colors (green, blue, yellow, red), wire them to the status tokens. Darken them if the text-on-soft-background contrast fails.
- Keep the project's font if it declares one.

## 3. App shell skeleton

The template keeps the app's existing nav links, components and translation calls. Only the arrangement changes.

```vue
<template>
  <div class="app-shell" :class="{ 'nav-open': navOpen }">
    <aside class="sidebar" id="app-sidebar">
      <div class="sidebar-brand">
        <!-- existing logo / company name -->
      </div>
      <nav class="sidebar-nav" aria-label="Main">
        <router-link to="/" class="nav-item" exact-active-class="is-active">
          <svg class="nav-icon" aria-hidden="true"><!-- icon --></svg>
          <span>{{ t('nav.overview') }}</span>
        </router-link>
        <!-- one router-link per existing route; use active-class="is-active" for non-root routes -->
      </nav>
      <div class="sidebar-footer">
        <!-- profile menu, if it lived in the header -->
      </div>
    </aside>

    <div class="sidebar-backdrop" @click="navOpen = false"></div>

    <div class="main-column">
      <header class="topbar">
        <button class="menu-button" type="button" aria-label="Open navigation"
                aria-controls="app-sidebar" :aria-expanded="navOpen" @click="navOpen = !navOpen">
          <svg aria-hidden="true"><!-- menu icon --></svg>
        </button>
        <!-- page title or global filters, language switcher, actions -->
      </header>
      <main class="content">
        <router-view />
      </main>
    </div>
  </div>
</template>
```

Script additions: a `navOpen` ref; a `watch` on `route.fullPath` that closes the drawer; a `keydown` listener for Escape, added in `onMounted` and removed in `onBeforeUnmount`.

```css
.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
  background: var(--color-bg);
}
.sidebar {
  position: sticky; top: 0; height: 100vh;
  display: flex; flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  padding: var(--space-5) var(--space-3);
  overflow-y: auto;
}
.sidebar-brand { padding: 0 var(--space-3) var(--space-6); }
.sidebar-nav { display: flex; flex-direction: column; gap: var(--space-1); }
.sidebar-footer { margin-top: auto; padding-top: var(--space-4); border-top: 1px solid var(--color-border); }
.nav-item {
  display: flex; align-items: center; gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-text-secondary);
  font-size: var(--text-sm); font-weight: 500;
  text-decoration: none;
}
.nav-item:hover { background: var(--color-surface-muted); color: var(--color-text); }
.nav-item.is-active { background: var(--color-accent-soft); color: var(--color-accent); }
.nav-item:focus-visible, .menu-button:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 2px; }
.nav-icon { width: 18px; height: 18px; flex-shrink: 0; }

.main-column { min-width: 0; display: flex; flex-direction: column; }
.topbar {
  position: sticky; top: 0; z-index: 50;
  height: var(--topbar-height);
  display: flex; align-items: center; gap: var(--space-4);
  padding: 0 var(--space-8);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}
.menu-button { display: none; }
.content { width: 100%; max-width: var(--content-max-width); margin: 0 auto; padding: var(--space-8); }
.sidebar-backdrop { display: none; }

@media (max-width: 1024px) {
  .app-shell { grid-template-columns: minmax(0, 1fr); }
  .sidebar {
    position: fixed; inset: 0 auto 0 0; width: var(--sidebar-width); z-index: 200;
    transform: translateX(-100%); transition: transform 0.2s ease;
  }
  .nav-open .sidebar { transform: translateX(0); box-shadow: var(--shadow-md); }
  .nav-open .sidebar-backdrop { display: block; position: fixed; inset: 0; z-index: 150; background: rgba(15, 23, 42, 0.4); }
  .menu-button { display: inline-flex; }
  .topbar, .content { padding-left: var(--space-4); padding-right: var(--space-4); }
}
@media (prefers-reduced-motion: reduce) { .sidebar { transition: none; } }
```

Watch out for these:
- Modals that used `z-index` below 100 may now sit under the sticky top bar or the drawer. Give modals a value above 200.
- Elements positioned with `top: 70px` (the old header height) need to move to `var(--topbar-height)`.
- If a global filter bar spanned the full width under the old header, place it at the top of `.content` or inside the top bar. Don't hide it.

## 4. Shared component patterns

- **Card**: `background: var(--color-surface); border: 1px solid var(--color-border); border-radius: var(--radius-lg); padding: var(--space-6);`. The header row uses `display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4)`.
- **Table**: headers in `--text-xs`, uppercase, `letter-spacing: 0.04em`, `--color-text-muted`, on `--color-surface-muted`. Cells get `--space-3` × `--space-4` padding and a 1px bottom border. Rows hover on `--color-surface-muted`. Wrap the table in `overflow-x: auto`.
- **Buttons**: the primary button uses an `--color-accent` background, white text, `--radius-md`, `--space-2` × `--space-4` padding and weight 500. The secondary button has a surface background and a border. Disabled buttons use `opacity: 0.5; cursor: not-allowed`.
- **Badge**: a pill shape with `--text-xs`, weight 500, a soft status background and the strong status text color.
- **KPI tile**: a label in `--text-sm` `--color-text-secondary`, the value in `--text-2xl` weight 600 with `font-variant-numeric: tabular-nums`, and an optional delta in a status color.
- **Empty and loading states**: centered, with `--space-10` padding and muted text. Use the same component or pattern everywhere.
