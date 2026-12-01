---
name: saas-ui-redesign
description: Redesigns a Vue 3 application's UI into a modern SaaS-style interface. Replaces the top navigation bar with a vertical sidebar, applies a consistent design system with CSS custom properties, and produces a polished professional look. Use this skill when asked to redesign the UI, modernize the layout, add a sidebar, or improve the visual polish of a Vue 3 app.
---

# SaaS UI Redesign Skill

Transforms a Vue 3 application with a top navigation bar into a modern SaaS-style interface with a vertical left sidebar, a consistent design token system, and a polished professional look. Follow every phase in order. Do not skip phases.

---

## Phase 0: Check Whether the Redesign Is Already Applied

Run this check first so the skill is not applied twice.

1. If `client/src/components/AppSidebar.vue` exists AND `client/src/App.vue` has no `.top-nav` or `.nav-tabs` element, the sidebar layout is already in place. Skip Phases 1 to 4 and go to Phase 5 (FilterBar) and Phase 6 (view audit).
2. If `client/src/composables/useSidebar.js` exists, the collapse state is already shared. Do not create a second `sidebar-collapsed` store (see Phase 4).
3. Report which phases you skipped and why.

---

## Phase 1: Discover the Existing Layout

Before writing any code, read and understand the existing structure.

1. Read `client/src/App.vue` in full — identify:
   - The top nav HTML element and its CSS class name
   - All `<router-link>` entries (extract path + label for every nav item)
   - Any global CSS variables already defined (`:root { ... }`)
   - Any components rendered in the layout (FilterBar, ProfileMenu, etc.)
   - The `<main>` or content wrapper element and its class

2. Read `client/src/main.js` — extract all routes (path + component name).

3. Glob `client/src/components/*.vue` — note which components are layout-level (nav, header, filter bar, profile menu) vs content-level (modals, tables).

4. Read the `<style>` section of `App.vue` completely — you will need to replace it wholesale.

Record your findings mentally before proceeding.

---

## Phase 2: Define the Design System

Establish CSS custom properties that every component will share. These go in the global `<style>` block of `App.vue` (not scoped).

Use exactly these tokens (adjust hue only if the existing app has a strong brand color):

```css
:root {
  /* Sidebar */
  --sidebar-width: 240px;
  --sidebar-bg: #0f172a;
  --sidebar-text: #94a3b8;
  --sidebar-text-active: #f8fafc;
  --sidebar-hover-bg: #1e293b;
  --sidebar-active-bg: #1e40af;
  --sidebar-active-indicator: #3b82f6;
  --sidebar-border: #1e293b;

  /* Surface */
  --bg: #f1f5f9;
  --surface: #ffffff;
  --surface-raised: #ffffff;
  --border: #e2e8f0;
  --border-subtle: #f1f5f9;

  /* Typography */
  --text-primary: #0f172a;
  --text-secondary: #475569;
  --text-muted: #94a3b8;
  --text-inverse: #f8fafc;

  /* Brand */
  --brand: #2563eb;
  --brand-hover: #1d4ed8;
  --brand-subtle: #eff6ff;

  /* Status */
  --success: #16a34a;
  --success-bg: #dcfce7;
  --warning: #d97706;
  --warning-bg: #fef9c3;
  --danger: #dc2626;
  --danger-bg: #fee2e2;
  --info: #0284c7;
  --info-bg: #e0f2fe;

  /* Spacing scale */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 20px;
  --space-6: 24px;
  --space-8: 32px;
  --space-10: 40px;

  /* Radius */
  --radius-sm: 4px;
  --radius: 8px;
  --radius-lg: 12px;
  --radius-full: 9999px;

  /* Shadow */
  --shadow-sm: 0 1px 2px rgba(0,0,0,0.05);
  --shadow: 0 1px 3px rgba(0,0,0,0.1), 0 1px 2px rgba(0,0,0,0.06);
  --shadow-md: 0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06);
  --shadow-lg: 0 10px 15px -3px rgba(0,0,0,0.1), 0 4px 6px -2px rgba(0,0,0,0.05);

  /* Transitions */
  --transition: 150ms ease;
}
```

---

## Phase 3: Create the Sidebar Component

Create `client/src/components/AppSidebar.vue`.

### Structure requirements

The sidebar must have three vertical zones:
1. **Brand zone** (top) — app logo/name and subtitle
2. **Navigation zone** (middle, `flex: 1`, scrollable) — all nav links
3. **User zone** (bottom) — user avatar, name, email, and a settings/logout link if the app has auth

### Navigation items

Extract every `<router-link>` from the existing `App.vue` nav. For each one, map it to an SVG icon. Use these inline SVG icons (24×24 viewBox, `stroke="currentColor"`, `fill="none"`, `stroke-width="2"`, `stroke-linecap="round"`, `stroke-linejoin="round"`):

| Label keyword | Icon path |
|---|---|
| overview / dashboard / home | `<polyline points="3 9 12 2 21 9"/><path d="M9 22V12h6v10M3 9v13h18V9"/>` |
| inventory / stock | `<path d="M3 9l9-7 9 7v11a2 2 0 01-2 2H5a2 2 0 01-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>` |
| orders | `<path d="M6 2L3 6v14a2 2 0 002 2h14a2 2 0 002-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 01-8 0"/>` |
| finance / spending / cost | `<line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 000 7h5a3.5 3.5 0 010 7H6"/>` |
| demand / forecast / trend | `<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>` |
| reports / analytics | `<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>` |
| restock / restocking | `<path d="M21 16V8a2 2 0 00-1-1.73l-7-4a2 2 0 00-2 0l-7 4A2 2 0 003 8v8a2 2 0 001 1.73l7 4a2 2 0 002 0l7-4A2 2 0 0021 16z"/>` |
| settings | `<circle cx="12" cy="12" r="3"/><path d="M19.07 4.93a10 10 0 010 14.14M4.93 4.93a10 10 0 000 14.14"/>` |
| fallback (any other) | `<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/>` |

Match by checking if the route label (lowercased) **contains** the keyword.

### Active state

Use `useRoute()` from vue-router. A nav item is active when `route.path === item.path` OR (for the root path `/`) when `route.path === '/'`.

### User zone

If the app has a `useAuth` composable, import it and display `currentUser.name`, `currentUser.email`, and an avatar circle with initials via `getInitials()`. Otherwise render a static placeholder.

Include a collapse toggle button in the brand zone (a `«` / `»` chevron icon). When collapsed, sidebar shrinks to 56px — show only icons centered, hide all text.

Get the collapsed state from the shared composable `client/src/composables/useSidebar.js` by calling `const { collapsed, toggle, isSmallScreen } = useSidebar()`. It stores the preference in `localStorage` under `sidebar-collapsed`, and it forces the sidebar collapsed on screens narrower than 1024px. Do not read `localStorage` directly in the component.

### Scoped CSS for AppSidebar.vue

```css
.sidebar {
  position: fixed;
  left: 0; top: 0; bottom: 0;
  width: var(--sidebar-width);
  background: var(--sidebar-bg);
  border-right: 1px solid var(--sidebar-border);
  display: flex;
  flex-direction: column;
  z-index: 100;
  transition: width var(--transition);
  overflow: hidden;
}

.sidebar.collapsed { width: 56px; }

.brand {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-5) var(--space-4);
  border-bottom: 1px solid var(--sidebar-border);
  min-height: 64px;
}

.brand-text { overflow: hidden; white-space: nowrap; }
.brand-name { font-size: 15px; font-weight: 700; color: var(--text-inverse); }
.brand-sub  { font-size: 11px; color: var(--sidebar-text); margin-top: 1px; }

.collapse-btn {
  background: none; border: none; cursor: pointer;
  color: var(--sidebar-text); padding: var(--space-1);
  border-radius: var(--radius-sm); flex-shrink: 0;
  transition: color var(--transition), background var(--transition);
}
.collapse-btn:hover { color: var(--text-inverse); background: var(--sidebar-hover-bg); }

nav { flex: 1; overflow-y: auto; padding: var(--space-3) 0; }

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-4);
  margin: 1px var(--space-2);
  border-radius: var(--radius);
  color: var(--sidebar-text);
  text-decoration: none;
  font-size: 13.5px;
  font-weight: 500;
  white-space: nowrap;
  transition: background var(--transition), color var(--transition);
  position: relative;
}

.nav-item:hover { background: var(--sidebar-hover-bg); color: var(--text-inverse); }

.nav-item.active {
  background: var(--sidebar-active-bg);
  color: var(--text-inverse);
}

.nav-item.active::before {
  content: '';
  position: absolute;
  left: -8px; top: 25%; bottom: 25%;
  width: 3px;
  background: var(--sidebar-active-indicator);
  border-radius: 0 2px 2px 0;
}

.nav-icon { width: 18px; height: 18px; flex-shrink: 0; }
.nav-label { overflow: hidden; transition: opacity var(--transition), width var(--transition); }
.collapsed .nav-label { opacity: 0; width: 0; }
.collapsed .nav-item { justify-content: center; padding: var(--space-2); }
.collapsed .nav-item::before { display: none; }

.user-zone {
  border-top: 1px solid var(--sidebar-border);
  padding: var(--space-3) var(--space-4);
}

.user-info {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2);
  border-radius: var(--radius);
  cursor: pointer;
  transition: background var(--transition);
}
.user-info:hover { background: var(--sidebar-hover-bg); }

.avatar {
  width: 32px; height: 32px; border-radius: 50%;
  background: var(--brand);
  color: white;
  display: flex; align-items: center; justify-content: center;
  font-size: 12px; font-weight: 700; flex-shrink: 0;
}

.user-name  { font-size: 13px; font-weight: 600; color: var(--text-inverse); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.user-email { font-size: 11px; color: var(--sidebar-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.collapsed .user-info { justify-content: center; padding: var(--space-2); }
.collapsed .user-text  { display: none; }
```

---

## Phase 4: Rewrite App.vue Layout

Replace the entire `<template>` and `<style>` in `App.vue`. Keep all existing `<script>` logic (imports, refs, methods) intact — only restructure the template and replace the styles.

### New template structure

```html
<template>
  <div class="app-shell">
    <AppSidebar />

    <div class="app-body" :class="{ 'sidebar-collapsed': collapsed }">
      <!-- Top bar: FilterBar on the left, action buttons on the right -->
      <header class="topbar">
        <FilterBar class="topbar-filters" />
        <div class="topbar-actions">
          <!-- Keep LanguageSwitcher and ProfileMenu here if they exist -->
        </div>
      </header>

      <main class="main-content">
        <router-view />
      </main>
    </div>

    <!-- Keep any existing modals (ProfileDetailsModal, TasksModal, etc.) -->
  </div>
</template>
```

**Important details:**
- Import `AppSidebar` and add it to `components`
- Get `collapsed` from `useSidebar()` (see `client/src/composables/useSidebar.js`) and bind it as `:class="{ 'sidebar-collapsed': collapsed }"`. Do not create a separate `sidebarCollapsed` ref in `App.vue`, because the sidebar and the app shell must read the same state.
- Add `useSidebar` to the imports in `App.vue`'s `<script>`. This is the one allowed change to that section.
- The `.app-body` left margin equals `var(--sidebar-width)` normally and `56px` when collapsed — use a CSS class rather than inline style
- The topbar is sticky (`position: sticky; top: 0; z-index: 50`)
- Remove the old `.top-nav` and `.nav-tabs` entirely

### New App.vue global styles

Replace the entire `<style>` (non-scoped) with:

```css
/* --- Reset & base --- */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', sans-serif;
  font-size: 14px;
  line-height: 1.5;
  color: var(--text-primary);
  background: var(--bg);
  -webkit-font-smoothing: antialiased;
}

/* --- Shell layout --- */
.app-shell { display: flex; min-height: 100vh; }

.app-body {
  flex: 1;
  margin-left: var(--sidebar-width);
  transition: margin-left var(--transition);
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  min-width: 0;
}

.app-body.sidebar-collapsed { margin-left: 56px; }

/* --- Topbar --- */
.topbar {
  position: sticky; top: 0; z-index: 50;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 var(--space-6);
  height: 56px;
  box-shadow: var(--shadow-sm);
}

.topbar-filters { flex: 1; }
.topbar-actions { display: flex; align-items: center; gap: var(--space-3); flex-shrink: 0; }

/* --- Main content --- */
.main-content {
  flex: 1;
  padding: var(--space-6);
  max-width: 1400px;
  width: 100%;
}

/* --- Shared page structure --- */
.page-header { margin-bottom: var(--space-6); }
.page-header h2 { font-size: 22px; font-weight: 700; color: var(--text-primary); }
.page-header p  { font-size: 14px; color: var(--text-secondary); margin-top: var(--space-1); }

/* --- Cards --- */
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  padding: var(--space-6);
  margin-bottom: var(--space-5);
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--space-5);
  gap: var(--space-4);
}

.card-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

/* --- Stats grid --- */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}

.stat-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: var(--space-5);
  box-shadow: var(--shadow-sm);
}

.stat-card.success { border-left: 3px solid var(--success); }
.stat-card.warning { border-left: 3px solid var(--warning); }
.stat-card.danger  { border-left: 3px solid var(--danger);  }
.stat-card.info    { border-left: 3px solid var(--info);    }

.stat-label { font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-muted); margin-bottom: var(--space-2); }
.stat-value { font-size: 26px; font-weight: 700; color: var(--text-primary); }

/* --- Tables --- */
.table-container { overflow-x: auto; }

table { width: 100%; border-collapse: collapse; }

thead th {
  text-align: left;
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-muted);
  padding: var(--space-3) var(--space-4);
  border-bottom: 1px solid var(--border);
  white-space: nowrap;
  background: var(--surface);
}

tbody td {
  padding: var(--space-3) var(--space-4);
  border-bottom: 1px solid var(--border-subtle);
  font-size: 13.5px;
  color: var(--text-primary);
  vertical-align: middle;
}

tbody tr:last-child td { border-bottom: none; }
tbody tr:hover td { background: #f8fafc; }

/* --- Badges --- */
.badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 10px;
  border-radius: var(--radius-full);
  font-size: 11.5px;
  font-weight: 600;
  white-space: nowrap;
}

.badge.success, .badge-success { background: var(--success-bg); color: var(--success); }
.badge.warning, .badge-warning { background: var(--warning-bg); color: var(--warning); }
.badge.danger,  .badge-danger  { background: var(--danger-bg);  color: var(--danger);  }
.badge.info,    .badge-info    { background: var(--info-bg);    color: var(--info);    }

/* --- Buttons --- */
.btn {
  display: inline-flex; align-items: center; gap: var(--space-2);
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius);
  font-size: 13.5px; font-weight: 600;
  cursor: pointer; border: none;
  transition: background var(--transition), box-shadow var(--transition), opacity var(--transition);
  white-space: nowrap;
}

.btn-primary { background: var(--brand); color: white; box-shadow: var(--shadow-sm); }
.btn-primary:hover:not(:disabled) { background: var(--brand-hover); box-shadow: var(--shadow); }
.btn-primary:disabled { opacity: 0.45; cursor: not-allowed; }

.btn-secondary {
  background: var(--surface); color: var(--text-secondary);
  border: 1px solid var(--border); box-shadow: var(--shadow-sm);
}
.btn-secondary:hover { background: var(--bg); }

/* --- Form elements --- */
.form-input, .form-select {
  width: 100%;
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  font-size: 13.5px;
  color: var(--text-primary);
  background: var(--surface);
  outline: none;
  transition: border-color var(--transition), box-shadow var(--transition);
}

.form-input:focus, .form-select:focus {
  border-color: var(--brand);
  box-shadow: 0 0 0 3px rgba(37,99,235,0.1);
}

/* --- Loading / error states --- */
.loading { padding: var(--space-10); text-align: center; color: var(--text-muted); }
.error   { padding: var(--space-6); text-align: center; color: var(--danger); background: var(--danger-bg); border-radius: var(--radius); }
```

---

## Phase 5: Update FilterBar for the Topbar

Read `client/src/components/FilterBar.vue`. The existing FilterBar was designed as a full-width horizontal bar below the top nav. In the new layout it sits inside the 56px topbar alongside the action buttons.

Update its scoped styles so it renders as a compact horizontal row of selects with no outer background/border/padding of its own:

```css
.filter-bar {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  flex-wrap: nowrap;
}

.filter-group {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.filter-label {
  font-size: 12px;
  font-weight: 500;
  color: var(--text-muted);
  white-space: nowrap;
}

select.filter-select {
  padding: 5px var(--space-3);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  font-size: 13px;
  color: var(--text-primary);
  background: var(--surface);
  cursor: pointer;
  outline: none;
  min-width: 120px;
}

select.filter-select:focus {
  border-color: var(--brand);
  box-shadow: 0 0 0 3px rgba(37,99,235,0.1);
}

.reset-btn {
  padding: 5px var(--space-3);
  font-size: 12px;
  font-weight: 600;
  color: var(--text-muted);
  background: none;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  cursor: pointer;
  white-space: nowrap;
  transition: color var(--transition), border-color var(--transition);
}

.reset-btn:hover:not(:disabled) { color: var(--brand); border-color: var(--brand); }
.reset-btn:disabled { opacity: 0.4; cursor: not-allowed; }
```

Remove any wrapper div background, border, padding, or fixed height from FilterBar that was meant to span the full viewport width.

---

## Phase 6: Audit Each View for Spacing Issues

After rewriting the layout, each view file in `client/src/views/` may have styles that assumed the old layout (e.g., full-width padding, fixed top offsets, hardcoded colors). For **each** view:

1. Read the view's `<style scoped>` section.
2. Replace any hardcoded color values (`#0f172a`, `#64748b`, `#e2e8f0`, `#f1f5f9`, `white`, `#3b82f6`, etc.) with the matching CSS variable from Phase 2.
3. Replace hardcoded spacing (`padding: 24px`, `margin: 16px`, etc.) with `var(--space-N)` equivalents.
4. Remove any `max-width` or `width: 100%` constraints on the outer wrapper — `main-content` in App.vue now handles this.
5. Do NOT change template HTML or JavaScript logic — only fix scoped CSS.

---

## Phase 7: Verify and Report

This skill does not create a git commit. Leave changes in the working tree for the user to review.

1. Run a quick sanity check: grep for any remaining raw `#0f172a` or `#64748b` color literals in `.vue` files under `client/src/` — replace any that were missed.

2. If the app is running (`http://localhost:3000`), verify the UI. Use the Playwright MCP tool (`mcp__playwright__*`) if it is connected. If it is not, use the in-app browser (`mcp__Claude_Browser__*`) or, failing that, headless Edge: `msedge --headless=new --dump-dom http://localhost:3000/`, which checks that the DOM renders but not the layout. Tell the user which method you used. Check:
   - Navigate to `http://localhost:3000`
   - Take a screenshot and verify: sidebar is visible on the left, main content fills the remaining width, top nav bar is gone
   - Click each nav item and verify active state highlights correctly
   - Click the collapse toggle and verify sidebar shrinks to icon-only mode
   - Navigate to at least 3 different views and verify consistent spacing

3. Report what was changed:
   - Files created
   - Files modified
   - Any color literals or spacing values that couldn't be cleanly mapped (list them for manual follow-up)

---

## Reference: Icon SVG Template

Use this wrapper for every icon in the sidebar:

```html
<svg class="nav-icon" viewBox="0 0 24 24" fill="none"
     stroke="currentColor" stroke-width="2"
     stroke-linecap="round" stroke-linejoin="round"
     aria-hidden="true">
  <!-- inner path here -->
</svg>
```

---

## Common Pitfalls to Avoid

- **Do not remove any `<script>` logic** — composable imports, refs, methods, event handlers must stay intact
- **Do not break the FilterBar's reactive bindings** — `v-model` and `@change` handlers must remain connected to `useFilters()`
- **Do not add a second router-view** — there must be exactly one `<router-view>` in `App.vue`
- **Do not hardcode the sidebar width in multiple places** — use `var(--sidebar-width)` everywhere
- **Do not hide overflow on `.app-body`** — views with dropdowns or tooltips need overflow visible
- **Active route detection**: use `route.path === item.path` not `$route.name` — names may not be set
- **Collapsed state sync**: the sidebar component writes to `localStorage`; `App.vue` reads it to add the `.sidebar-collapsed` class; if they get out of sync, use a shared composable with a `ref` instead of direct `localStorage` reads
