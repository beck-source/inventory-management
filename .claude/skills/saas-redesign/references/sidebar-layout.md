# Sidebar App Shell

Patterns for the left navigation shell. Follow the project's component style (this repo uses Options-wrapper `export default { setup() {} }` with Composition API; match whatever the target app uses). Sample code is illustrative: adapt names, routes, and i18n.

## Layout (App.vue)

```vue
<template>
  <div class="app-shell" :class="{ collapsed, 'drawer-open': drawerOpen }">
    <AppSidebar
      :collapsed="collapsed"
      :drawer-open="drawerOpen"
      @toggle-collapse="toggleCollapsed"
      @close-drawer="closeDrawer"
    />
    <div class="app-content">
      <header class="mobile-bar">
        <button class="icon-btn" aria-label="Open navigation" :aria-expanded="drawerOpen" @click="openDrawer">
          <Icon name="menu" />
        </button>
      </header>
      <!-- Existing filter bar becomes a sticky toolbar here -->
      <main class="main-content"><router-view /></main>
    </div>
    <div v-if="drawerOpen" class="backdrop" @click="closeDrawer" />
  </div>
</template>
```

```css
.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-w) minmax(0, 1fr); /* minmax(0) stops wide tables from forcing overflow */
  min-height: 100vh;
  background: var(--color-bg);
  color: var(--color-text);
  transition: grid-template-columns var(--transition);
}
.app-shell.collapsed { grid-template-columns: var(--sidebar-w-collapsed) minmax(0, 1fr); }
.main-content { max-width: var(--content-max); padding: var(--space-6); margin: 0 auto; width: 100%; }

.mobile-bar { display: none; }

@media (max-width: 767px) {
  .app-shell, .app-shell.collapsed { grid-template-columns: minmax(0, 1fr); }
  .mobile-bar { display: flex; padding: var(--space-3) var(--space-4); border-bottom: 1px solid var(--color-border); }
  .main-content { padding: var(--space-4); }
  .backdrop { position: fixed; inset: 0; background: rgb(15 23 42 / 0.5); z-index: 40; }
}
```

## Sidebar (AppSidebar.vue)

Structure: brand block, primary nav list, footer (profile menu, language switcher, theme toggle, collapse button).

```vue
<aside class="sidebar" :class="{ open: drawerOpen }" aria-label="Primary">
  <div class="brand">
    <span class="brand-mark"><!-- inline SVG logo or initials --></span>
    <span v-if="!collapsed" class="brand-name">{{ t('nav.companyName') }}</span>
  </div>

  <nav class="nav">
    <ul>
      <li v-for="item in items" :key="item.to">
        <router-link :to="item.to" class="nav-item" active-class="active" :exact-active-class="item.exact ? 'active' : ''"
          :title="collapsed ? item.label : null" @click="$emit('close-drawer')">
          <Icon :name="item.icon" />
          <span v-if="!collapsed" class="nav-label">{{ item.label }}</span>
        </router-link>
      </li>
    </ul>
  </nav>

  <div class="sidebar-footer"><!-- ProfileMenu, LanguageSwitcher, theme toggle, collapse button --></div>
</aside>
```

Notes:
- `router-link` adds `aria-current="page"` to the exact-active link automatically; style `[aria-current='page']` as well as `.active`. The root route `/` must use `exact` matching or it highlights on every page.
- Items are data-driven (`items` array: `to`, `icon`, `label` from the existing i18n keys). Key by `to`.
- When collapsed, hide labels but keep an accessible name: `aria-label` or `title` on the link.

```css
.sidebar {
  position: sticky; top: 0; height: 100vh;
  display: flex; flex-direction: column;
  background: var(--sidebar-bg); border-right: 1px solid var(--sidebar-border);
  padding: var(--space-4) var(--space-3);
  overflow-y: auto; overflow-x: hidden;
}
.nav ul { list-style: none; display: grid; gap: var(--space-1); }
.nav-item {
  display: flex; align-items: center; gap: var(--space-3);
  height: 40px; padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-text-muted); text-decoration: none;
  font-size: var(--text-sm); font-weight: 500;
  transition: background var(--transition), color var(--transition);
}
.nav-item:hover { background: var(--sidebar-item-hover); color: var(--color-text); }
.nav-item.active, .nav-item[aria-current='page'] { background: var(--sidebar-item-active-bg); color: var(--sidebar-item-active-fg); }
.sidebar-footer { margin-top: auto; display: grid; gap: var(--space-2); padding-top: var(--space-4); border-top: 1px solid var(--sidebar-border); }

@media (max-width: 767px) {
  /* Off-canvas drawer: always full width labels (ignore collapsed state) */
  .sidebar { position: fixed; inset: 0 auto 0 0; width: var(--sidebar-w); z-index: 50;
    transform: translateX(-100%); transition: transform var(--transition); }
  .sidebar.open { transform: translateX(0); box-shadow: var(--shadow-lg); }
}
```

On mobile, pass `collapsed = false` to the sidebar (compute `effectiveCollapsed = collapsed && !isMobile`) so labels are visible in the drawer.

## Composables

```js
// composables/useSidebar.js
import { ref, watch, onMounted, onBeforeUnmount } from 'vue'
const KEY = 'sidebar-collapsed'
// Module-level refs so every component shares one sidebar state.
const collapsed = ref(localStorage.getItem(KEY) === '1')
const drawerOpen = ref(false)
watch(collapsed, v => localStorage.setItem(KEY, v ? '1' : '0'))

export function useSidebar() {
  const onKey = e => { if (e.key === 'Escape') drawerOpen.value = false }
  onMounted(() => window.addEventListener('keydown', onKey))
  onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
  return {
    collapsed, drawerOpen,
    toggleCollapsed: () => { collapsed.value = !collapsed.value },
    openDrawer: () => { drawerOpen.value = true },
    closeDrawer: () => { drawerOpen.value = false }
  }
}
```

```js
// composables/useTheme.js
import { ref, watch } from 'vue'
const KEY = 'theme'
// Saved choice wins; otherwise follow the OS preference.
const stored = localStorage.getItem(KEY)
const theme = ref(stored || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'))
// Set the attribute immediately (not only in a watcher) to avoid a light flash on load.
document.documentElement.dataset.theme = theme.value
watch(theme, v => { document.documentElement.dataset.theme = v; localStorage.setItem(KEY, v) })

export function useTheme() {
  return { theme, toggleTheme: () => { theme.value = theme.value === 'dark' ? 'light' : 'dark' } }
}
```

Also close the drawer on route change (`watch(() => route.path, closeDrawer)`).

## Accessibility checklist
- `<aside aria-label>` containing `<nav>`; `aria-current="page"` on active link.
- Menu button: `aria-label`, `aria-expanded`; collapse button: `aria-pressed` or label that reflects state.
- Esc closes drawer; focus moves into the drawer on open and returns to the menu button on close.
- Visible `:focus-visible` ring on every interactive element.
- Popover menus in the footer (profile menu) must open upward or stay inside the viewport, since the footer sits at the bottom edge; check they are not clipped by `overflow: hidden`.
