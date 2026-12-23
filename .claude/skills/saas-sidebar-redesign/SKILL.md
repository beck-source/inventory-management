---
name: saas-sidebar-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface with a vertical left navigation sidebar replacing the top nav bar, a consistent spacing scale, and a polished professional look. Use when asked to restyle the app shell, move navigation to a sidebar, modernize the look, or make the UI feel like a SaaS product. Covers the app layout shell, nav, design tokens, and page-level spacing; does not change routes, data, or business logic.
---

# SaaS Sidebar Redesign (Vue 3)

Turns a top-nav Vue 3 app into a SaaS-style shell: a fixed left sidebar holding primary navigation, a slim top bar for page context and account controls, and a content area that follows one spacing scale and one set of design tokens.

This skill changes presentation only. Routes, API calls, composables, filter logic, i18n keys, and data shapes stay as they are.

## When to use

- The user asks for a sidebar, a "SaaS look", a modern/professional redesign, or consistent spacing.
- The app shell (header + nav tabs) needs to move to a left column.

Do not use it for a single component restyle. Use it for the shell and the global design system.

## Repo rules that apply (read first)

- `CLAUDE.md` says any time a `.vue` file is created or significantly modified, delegate to the **vue-expert** agent. The shell change touches `App.vue`, new layout components, and most views, so route the `.vue` edits through vue-expert. Give it this skill's plan and the checklist below.
- Design system from `CLAUDE.md`: slate/gray palette (`#0f172a`, `#64748b`, `#e2e8f0`), status colors green/blue/yellow/red, **no emojis in the UI**, custom SVG charts (do not swap in a chart library).
- Add a comment above any non-obvious CSS or layout logic (`CLAUDE.md`: "Always document non-obvious logic changes with comments").
- Keep i18n: every visible label must still come from `client/src/locales/en.js` and `ja.js`. Add keys to both files when adding nav items.
- Do not commit unless asked.

## Step 1: Map the current shell

Before editing, record what exists so nothing is lost:

1. `client/src/App.vue`: the `<header class="top-nav">` block holds the logo (`nav.companyName`, `nav.subtitle`), the `router-link` tabs, `LanguageSwitcher`, and `ProfileMenu`. `FilterBar` sits between the header and `<main class="main-content">`. Global styles (`body`, `.card`, `.stat-card`, `.badge`, `.table-container`, `.page-header`, `.loading`, `.error`) are unscoped in `App.vue`.
2. Nav items today: Overview `/`, Inventory `/inventory`, Orders `/orders`, Finance `/spending`, Demand Forecast `/demand`, Restocking `/restocking`, Reports `/reports`. The Backlog view exists but is not in the nav. Check `client/src/router` (or the router setup in `main.js`) before assuming a route list.
3. Views to check for page-level spacing: `client/src/views/*.vue`. Dashboard.vue and Spending.vue are the largest and have the most local styles.

Grep for hard-coded paddings and colors so the scale can replace them: `grep -rn "padding:\|margin:\|gap:" client/src`.

## Step 2: Define the design tokens

Put tokens in `:root` in `App.vue` (or a new `client/src/styles/tokens.css` imported from `main.js`). Use these as the starting point and keep existing hues where the app already relies on them.

```css
:root {
  /* Surfaces */
  --bg-app: #f8fafc;          /* page background */
  --bg-surface: #ffffff;      /* cards, topbar */
  --bg-sidebar: #0f172a;      /* slate-900 sidebar */
  --bg-sidebar-hover: #1e293b;
  --bg-sidebar-active: #1e3a5f;

  /* Text */
  --text-primary: #0f172a;
  --text-secondary: #64748b;
  --text-on-dark: #e2e8f0;
  --text-on-dark-muted: #94a3b8;

  /* Borders */
  --border: #e2e8f0;

  /* Accent and status (green/blue/yellow/red per CLAUDE.md) */
  --accent: #2563eb;
  --success: #16a34a;
  --warning: #ca8a04;
  --danger: #dc2626;

  /* Spacing scale (4px base). Use only these values. */
  --space-1: 0.25rem;  /* 4px  */
  --space-2: 0.5rem;   /* 8px  */
  --space-3: 0.75rem;  /* 12px */
  --space-4: 1rem;     /* 16px */
  --space-5: 1.5rem;   /* 24px */
  --space-6: 2rem;     /* 32px */

  /* Radius, elevation, layout */
  --radius-sm: 6px;
  --radius-md: 10px;
  --shadow-card: 0 1px 2px rgba(15, 23, 42, 0.04), 0 1px 3px rgba(15, 23, 42, 0.06);
  --sidebar-width: 248px;
  --sidebar-width-collapsed: 72px;
  --topbar-height: 56px;
}
```

Rules:
- Every margin, padding, and gap uses `--space-*`. No one-off values like `13px` or `1.1rem`.
- Font: keep the existing Inter stack. Use one size ramp: page title 1.5rem/600, section title 1rem/600, body 0.875rem, meta/label 0.75rem uppercase with letter-spacing 0.04em.
- Cards use `--bg-surface`, a 1px `--border`, `--radius-md`, and `--shadow-card`. Do not add gradients or colored drop shadows.

## Step 3: Build the shell

Target structure:

```
.app-shell  (display:flex; min-height:100vh)
├── AppSidebar.vue   (position:sticky; height:100vh; width:var(--sidebar-width))
│     brand block, grouped nav links, footer with user + language
└── .app-main       (flex:1; min-width:0; display:flex; flex-direction:column)
      ├── AppTopbar.vue  (height:var(--topbar-height); page title/breadcrumb; ProfileMenu on the right)
      ├── FilterBar      (kept; sits under the topbar, full width of .app-main)
      └── main.main-content (padding: var(--space-5) var(--space-6); max-width ~1440px)
            <router-view />
```

Sidebar details:
- Group links under small headings, for example **Overview** (Dashboard), **Operations** (Inventory, Orders, Restocking), **Planning** (Demand Forecast, Reports), **Finance** (Finance). Group names are new i18n keys.
- Each link is a `router-link` with `:class="{ active: ... }"`. Keep the existing `$route.path` active check, or use `route.matched` so sub-routes still highlight their parent.
- Active state: background `--bg-sidebar-active`, text white, a 3px accent bar on the left edge. Hover: `--bg-sidebar-hover`. Include an icon per link using inline SVG (no emojis, no icon font dependency).
- Visible focus ring on every link (`outline: 2px solid` with an offset). Do not remove outlines.
- Under 1024px, the sidebar collapses off-canvas behind a hamburger button in the topbar. Use a `ref` for open state, close on route change and on Escape, and trap focus while it is open.
- Optional: a collapse toggle that shrinks the sidebar to `--sidebar-width-collapsed` (icons only, with `title` tooltips and `aria-label`). Persist the choice in `localStorage`.

Keep the logo and company name at the top of the sidebar. Move `LanguageSwitcher` and `ProfileMenu` out of the header: language goes in the sidebar footer, profile goes in the topbar right side. Their emitted events (`show-profile-details`, `show-tasks`) must still be wired in `App.vue`.

Remove `.top-nav` and `.nav-tabs` styles once nothing references them. Confirm with grep first.

## Step 4: Page-level consistency

- Each view starts with the same header block: `.page-header` with title, one-line description, and an actions slot on the right. Use this on every view, not one-off headers.
- Stat grids: one `display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: var(--space-4)`.
- Tables: wrap in `.table-container` (border, radius, overflow-x auto). Header cells use the small uppercase label style. Row height is consistent (padding `--space-3` vertical).
- Replace local `.card` padding overrides with `--space-5`, or `--space-4` for dense cards. Keep the number of card variants down to two.
- Status badges use the four status colors only. Map them through a single `.badge` modifier set.

Do not change chart geometry or SVG viewBoxes. Only change the containers around them.

## Step 5: Responsive and accessibility

- Breakpoints: `1280px` (condense padding), `1024px` (sidebar becomes a drawer), `768px` (single-column stat grids, horizontal scroll for tables).
- Contrast: body text `--text-primary` on white, sidebar text at least `#cbd5e1` on `#0f172a`. Check with the WCAG AA ratio (4.5:1 for body).
- Landmarks: `<aside>` for the sidebar with `aria-label="Main navigation"`, `<header>` for the topbar, `<main>` for content. Only one `<main>`.
- `v-for` keys: use `item.id`, `item.sku`, `item.month`, never the index (`CLAUDE.md`).

## Step 6: Verify in the browser

Use the Playwright MCP tools (`CLAUDE.md`). The frontend runs at `http://localhost:3000` and the API at `http://localhost:8001`. Start them with `/start` if they are not running.

1. Navigate to each route: `/`, `/inventory`, `/orders`, `/spending`, `/demand`, `/restocking`, `/reports`.
2. At 1440px and 390px wide, take screenshots and check: no horizontal page scroll, sidebar active state matches the route, drawer opens and closes on mobile, no text clipped in cards or tables.
3. Check the browser console for Vue warnings (`browser_console_messages`).
4. Switch language to Japanese and confirm the sidebar labels fit (Japanese is often shorter, but check long labels such as the Demand Forecast entry).
5. Run `cd client && npm run build` to confirm the build passes.

Report what passed and what did not, with the console output if anything failed.

## Checklist

- [ ] Shell moved to left sidebar; `.top-nav` and `.nav-tabs` removed with no dangling references
- [ ] Tokens defined in `:root`; no hard-coded spacing outside the scale
- [ ] All nav labels come from i18n, in both `en.js` and `ja.js`
- [ ] Active route highlighted in the sidebar for every route, including sub-routes
- [ ] Mobile drawer with focus management and Escape to close
- [ ] `ProfileMenu` and `LanguageSwitcher` still work and still emit their events
- [ ] No emojis; icons are inline SVG
- [ ] `.vue` edits delegated to vue-expert per `CLAUDE.md`
- [ ] Non-obvious CSS and layout logic has comments
- [ ] Playwright check at desktop and mobile widths; `npm run build` passes
