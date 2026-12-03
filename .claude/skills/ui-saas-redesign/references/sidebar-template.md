# Sidebar Template

Starting point for the left sidebar and app shell. Adapt labels to the app's i18n keys. Use the design tokens from `design-tokens.md`.

## App Shell Markup

Replace the top-nav `<header>` and the `<router-view>` wrapper with this structure. The app root becomes a row, not a column.

```vue
<template>
  <div class="app">
    <aside class="sidebar" :class="{ collapsed: sidebarCollapsed }">
      <div class="sidebar-brand">
        <span class="brand-mark" aria-hidden="true">CC</span>
        <div class="brand-text">
          <span class="brand-name">{{ t('nav.companyName') }}</span>
          <span class="brand-sub">{{ t('nav.subtitle') }}</span>
        </div>
      </div>

      <nav class="sidebar-nav" aria-label="Main">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          :class="{ active: $route.path === item.path }"
          :aria-current="$route.path === item.path ? 'page' : null"
          :title="collapsedLabel(item)"
        >
          <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
               stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path :d="item.icon" />
          </svg>
          <span class="nav-label">{{ item.label }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <!-- Dropdowns open to the right, so they are not clipped by the sidebar edge -->
        <LanguageSwitcher />
        <ProfileMenu
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </div>
    </aside>

    <div class="main-column">
      <FilterBar />
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <!-- Modals stay outside the layout so position: fixed is not affected -->
    <ProfileDetailsModal :is-open="showProfileDetails" @close="showProfileDetails = false" />
    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>
```

Notes on the markup:

- `navItems` is a computed array in `setup()`: `{ path, label, icon }` where `label` comes from `t()` and `icon` is an SVG path string. Keep the list in one place so the rail and the full sidebar use the same data.
- The `aria-current` attribute is set by hand because `router-link`'s built-in `router-link-active` class matches prefixes (for example, `/orders` would match `/orders/123`). The `$route.path ===` check matches the app's existing exact-match behavior.
- `:title` gives the tooltip in rail mode. Use `collapsedLabel(item)` to return the label only when collapsed, so expanded items do not show a duplicate tooltip.
- `sidebarCollapsed` is a `ref(false)` in `setup()`, returned to the template. Only the user's manual toggle changes it. The breakpoint CSS handles the automatic rail. `collapsedLabel(item)` is a small helper that returns `item.label` when `sidebarCollapsed` or the viewport is narrow, otherwise `undefined`. Add the `ref` and helper to `setup()` in the app's root component.
- The template placeholders (`nav.companyName`, `nav.subtitle`, `showProfileDetails`, `showTasks`) are examples. Replace them with the app's real i18n keys and state names.

## Nav Icons

Use simple 24x24 stroke icons. Store the path data in `navItems`. Suggested starting points (Feather-style paths, hand-written so there is no dependency):

```js
const icons = {
  // Overview: grid of four squares
  overview: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  // Inventory: box
  inventory: 'M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z',
  // Orders: clipboard
  orders: 'M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2M8 2h8v4H8z',
  // Finance: dollar line
  finance: 'M12 1v22M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6',
  // Demand: trend line
  demand: 'M3 17l6-6 4 4 8-8M14 7h7v7',
  // Reports: bar chart
  reports: 'M18 20V10M12 20V4M6 20v-6'
}
```

If an icon needs a second path, use a `<path>` with multiple `d` commands or add a second `<path>` element in the template. Do not add an icon library.

## Sidebar CSS

```css
.app {
  display: flex;
  min-height: 100vh;
  background: var(--color-bg);
}

.sidebar {
  position: sticky;
  top: 0;
  align-self: flex-start;
  width: var(--sidebar-width);
  height: 100vh;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--sidebar-bg);
  border-right: 1px solid var(--color-border);
  /* Sticky keeps the nav visible while the page scrolls. align-self stops the
     sidebar from stretching to the full height of a long main column. */
  transition: width 0.2s ease;
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: var(--header-height);
  padding: 0 var(--space-5);
  border-bottom: 1px solid var(--color-border);
}

.brand-mark {
  width: 32px;
  height: 32px;
  border-radius: var(--radius-sm);
  background: var(--color-text-strong);
  color: #fff;
  font-size: var(--text-xs);
  font-weight: var(--weight-bold);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.brand-name {
  font-size: var(--text-sm);
  font-weight: var(--weight-bold);
  color: var(--color-text-strong);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-sub {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  white-space: nowrap;
}

.sidebar-nav {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-4) var(--space-3);
  overflow-y: auto;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-sm);
  color: var(--sidebar-text);
  text-decoration: none;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  transition: background-color 0.15s ease, color 0.15s ease;
}

.nav-item:hover {
  color: var(--sidebar-text-hover);
  background: var(--sidebar-hover-bg);
}

.nav-item.active {
  color: var(--sidebar-active-text);
  background: var(--sidebar-active-bg);
}

/* Focus ring for keyboard users. Not removed for mouse users, who see the
   hover state instead. */
.nav-item:focus-visible,
.sidebar-footer button:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

.nav-icon {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
}

.sidebar-footer {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-3);
  border-top: 1px solid var(--color-border);
}

/* Main column takes the remaining width. min-width: 0 stops a wide table
   inside it from pushing the sidebar off screen. */
.main-column {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.main-content {
  width: 100%;
  max-width: var(--content-max-width);
  padding: var(--space-6) var(--space-8);
}
```

## Dropdown Direction

The language switcher and profile menu currently open downward with `top: calc(100% + 0.5rem)`. In the sidebar footer, open them to the right of the trigger:

```css
.sidebar-footer .dropdown-menu {
  top: auto;
  bottom: 0;
  left: calc(100% + var(--space-2));
  right: auto;
}
```

Replace `.dropdown-menu` with the actual class name used in each component. Check the menu's `z-index` is above the main column but below the modals.

## Collapsed Rail

Below 1024px, the sidebar becomes an icon rail. Labels are hidden and the icon is centered.

```css
@media (max-width: 1024px) {
  .sidebar {
    width: var(--sidebar-rail-width);
  }

  .sidebar.collapsed {
    width: var(--sidebar-rail-width);
  }

  .brand-text,
  .nav-label {
    display: none;
  }

  .sidebar-brand,
  .nav-item,
  .sidebar-footer {
    justify-content: center;
  }

  .sidebar-brand {
    padding: 0;
  }

  .nav-item {
    padding: var(--space-2);
  }
}
```

Notes:

- `.collapsed` is a manual override. It is not needed for the breakpoint alone, but it lets the user expand the rail on a narrow screen if they want it.
- Use the `title` attribute on each nav item for the tooltip, as set in the markup.
- Confirm that the modals, which use `position: fixed`, still render above the sidebar. Their z-index (1000-2000) is higher than the sidebar, so they should. Test it.

## Main Column Sticky Header

The filter bar used to sit at `top: 70px` below the top nav. In the new layout it sits at the top of the main column:

```css
.main-column > .filter-bar {
  position: sticky;
  top: 0;
  z-index: 90;
}
```

Use the real class name of the `FilterBar` root element. Do not keep `top: 70px`.
