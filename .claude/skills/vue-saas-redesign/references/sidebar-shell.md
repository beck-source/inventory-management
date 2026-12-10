# Sidebar shell reference implementation

A complete, accessible pattern for a left sidebar with a responsive drawer. Adapt names, routes, icons, and i18n keys to the app; keep the app's existing `t()` keys and its existing router. The example uses the Composition API with `<script setup>`; if the project uses Options API with `setup()`, wrap the same logic in `setup()` and return what the template uses.

## Structure

```
<div class="app-shell">
  <aside class="sidebar" :class="{ open: drawerOpen }">  brand, nav, footer (utilities)
  <div class="sidebar-backdrop" v-if="drawerOpen">        mobile only
  <div class="main">
    <header class="topbar">                                menu button (mobile), global filters/actions
    <main class="content"><router-view /></main>
  </div>
</div>
```

## Template

```vue
<template>
  <div class="app-shell">
    <aside id="app-sidebar" class="sidebar" :class="{ open: drawerOpen }">
      <div class="sidebar-brand">
        <!-- logo mark + app name, using the app's existing title text -->
        <span class="brand-mark" aria-hidden="true"></span>
        <span class="brand-name">{{ t('nav.companyName') }}</span>
      </div>

      <nav class="sidebar-nav" aria-label="Main">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          @click="drawerOpen = false"
        >
          <svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path :d="item.icon" fill="none" stroke="currentColor" stroke-width="1.8"
                  stroke-linecap="round" stroke-linejoin="round" />
          </svg>
          <span class="nav-label">{{ item.label }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <!-- move existing language switcher / profile menu components here -->
      </div>
    </aside>

    <div v-if="drawerOpen" class="sidebar-backdrop" @click="drawerOpen = false"></div>

    <div class="main">
      <header class="topbar">
        <button class="menu-button" type="button" aria-controls="app-sidebar"
                :aria-expanded="drawerOpen" aria-label="Open navigation"
                @click="drawerOpen = !drawerOpen">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
        </button>
        <!-- existing global filter bar / page actions go here -->
      </header>
      <main class="content"><router-view /></main>
    </div>
  </div>
</template>
```

Build `navItems` from the app's existing routes and labels, in the same order as the old top nav:

```js
const navItems = computed(() => [
  { to: '/', label: t('nav.overview'), icon: 'M3 12l9-8 9 8M5 10v10h14V10' },
  // ...one entry per existing route, with its existing t() key
])
```

Icons: use simple 24px stroke paths (Lucide/Feather-style). Write the `d` strings inline; do not add an icon dependency unless the project already has one. No emoji.

Close the drawer on Escape:

```js
const drawerOpen = ref(false)
const onKey = (e) => { if (e.key === 'Escape') drawerOpen.value = false }
onMounted(() => window.addEventListener('keydown', onKey))
onUnmounted(() => window.removeEventListener('keydown', onKey))
```

## Styles (unscoped, in App.vue or the global stylesheet)

```css
.app-shell { min-height: 100vh; min-height: 100dvh; background: var(--color-bg); }

.sidebar {
  position: fixed; inset: 0 auto 0 0;
  width: var(--sidebar-width);
  display: flex; flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  z-index: var(--z-sidebar);
  overflow-y: auto;
}
.sidebar-brand { display: flex; align-items: center; gap: var(--space-3);
  height: var(--topbar-height); padding: 0 var(--space-4);
  border-bottom: 1px solid var(--color-border); font-weight: 600; }
.brand-mark { width: 24px; height: 24px; border-radius: var(--radius-sm); background: var(--color-primary); flex: none; }

.sidebar-nav { display: flex; flex-direction: column; gap: var(--space-1);
  padding: var(--space-3); flex: 1; }
.nav-item { display: flex; align-items: center; gap: var(--space-3);
  padding: var(--space-2) var(--space-3); border-radius: var(--radius-md);
  color: var(--color-text-muted); font-size: var(--text-base); font-weight: 500;
  text-decoration: none; }
.nav-item:hover { background: var(--color-surface-muted); color: var(--color-text); }
.nav-item.router-link-exact-active { background: var(--color-primary-tint); color: var(--color-primary); }
.nav-item:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }
.nav-icon { width: 20px; height: 20px; flex: none; }
.nav-label { min-width: 0; overflow-wrap: anywhere; }   /* long translations wrap instead of overflowing */

.sidebar-footer { padding: var(--space-3); border-top: 1px solid var(--color-border);
  display: flex; flex-direction: column; gap: var(--space-2); }

.main { margin-left: var(--sidebar-width); min-width: 0; }
.topbar { position: sticky; top: 0; z-index: var(--z-topbar);
  min-height: var(--topbar-height); display: flex; align-items: center; gap: var(--space-4);
  padding: 0 var(--space-5); background: var(--color-surface);
  border-bottom: 1px solid var(--color-border); }
.content { padding: var(--space-5); max-width: var(--content-max-width); margin: 0 auto; }

.menu-button { display: none; }
.sidebar-backdrop { display: none; }

@media (max-width: 900px) {
  .sidebar { transform: translateX(-100%); transition: transform 0.2s ease;
    z-index: var(--z-drawer); box-shadow: var(--shadow-lg); }
  .sidebar.open { transform: none; }
  .sidebar-backdrop { display: block; position: fixed; inset: 0;
    background: rgba(15, 23, 42, 0.4); z-index: var(--z-backdrop); }
  .main { margin-left: 0; }
  .menu-button { display: inline-flex; align-items: center; justify-content: center;
    width: 36px; height: 36px; border: 1px solid var(--color-border);
    border-radius: var(--radius-md); background: var(--color-surface); color: var(--color-text); }
  .menu-button svg { width: 20px; height: 20px; }
  .content { padding: var(--space-4); }
}

@media (prefers-reduced-motion: reduce) { .sidebar { transition: none; } }
```

## Notes

- `router-link-exact-active` fits flat routes; for sections with nested routes use `router-link-active` on the parent item instead, and keep the app's existing active-class logic if it has custom rules (for example `$route.path === '/x'`).
- If the old header held a global filter bar, keep its component unchanged and mount it inside `.topbar` (or in a row directly under it, since filter bars with four selects can be wider than one line). The goal is that it remains visible on the views that depend on it.
- A view that previously added top padding to clear a fixed header should drop that padding; look for it during the views pass.
- Modals should use `--z-modal` so they sit above the sidebar and the drawer.
