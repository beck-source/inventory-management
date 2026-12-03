---
name: saas-sidebar-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface with a left vertical navigation sidebar instead of a top nav bar, consistent spacing, and a polished professional look. Use when asked to restyle, modernize, or re-layout a Vue 3 app around a sidebar, or to move top navigation into a sidebar.
---

# SaaS Sidebar Redesign (Vue 3)

Turns a top-nav Vue 3 app into a sidebar-based SaaS layout: fixed left sidebar, slim top bar for page-level controls, a spacing and type scale applied everywhere, and consistent cards, tables and badges. It restyles and re-lays-out. It must not change behavior, routes, data flow or API calls.

## Ground rules

- **Preserve behavior.** No changes to routing, stores, composables, API clients or business logic. If a restyle needs a logic change, stop and ask.
- **Honor the project's own rules first.** Read `CLAUDE.md` (root and `client/`) before touching anything. If it says a specialist agent must handle `.vue` edits, delegate to it (for example `vue-expert` in this repo) and pass it this skill's steps.
- **Keep the project's design language** (palette, "no emojis in UI", chart style) unless the user asks to change it. This skill changes layout, spacing and polish, not brand colors.
- **No new dependencies** for icons or styling. Use inline SVG icons and plain CSS with custom properties.
- **Public repos:** never add private registry URLs or credentials while installing anything.
- **Do not commit.** Leave changes in the working tree for the user to review.

## Step 1: Survey (read-only)

1. Find the shell: the root component (usually `App.vue`) with the header, nav links, filter bars, `<router-view />` and global modals.
2. List nav destinations: from the router file and the existing links. Note which labels use i18n keys and which are hard-coded.
3. Inventory what is coupled to the top nav:
   - `position: sticky` / `fixed` elements with a `top:` value equal to the header height (filter bars, table headers, modals, toasts).
   - Header-only widgets (language switcher, profile menu, notifications).
   - Any `max-width` container on the main content.
   - Global CSS (usually unscoped in the root component): tokens, cards, tables, badges, stat tiles, buttons, forms.
   - Hard-coded colors, font sizes and paddings scattered through views.
4. Capture a **before** screenshot of 2 to 3 key pages if a browser tool is available (Playwright MCP in this repo).

Report the findings briefly, then proceed.

## Step 2: Design tokens

Define tokens once in the global stylesheet on `:root`. Reuse the project's existing colors as values; add only what is missing.

```css
:root {
  /* Spacing: 4px base. Use only these. */
  --space-1: 0.25rem; --space-2: 0.5rem; --space-3: 0.75rem; --space-4: 1rem;
  --space-5: 1.25rem; --space-6: 1.5rem; --space-8: 2rem; --space-10: 2.5rem;

  /* Type scale */
  --text-xs: 0.75rem; --text-sm: 0.875rem; --text-base: 0.9375rem;
  --text-lg: 1.125rem; --text-xl: 1.25rem; --text-2xl: 1.5rem;

  /* Radius and elevation */
  --radius-sm: 6px; --radius-md: 8px; --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);

  /* Layout */
  --sidebar-width: 248px;
  --sidebar-width-collapsed: 72px;
  --topbar-height: 56px;
  --content-max: 1440px;

  /* Colors: map to the project's existing palette */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-border: #e2e8f0;
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-primary: #2563eb;
  --color-primary-soft: #eff6ff;
}
```

Rules:
- Spacing between sibling blocks uses `--space-6`; padding inside cards uses `--space-5` or `--space-6`; gaps in grids use `--space-4` or `--space-5`. Pick one value per role and use it everywhere.
- Page title `--text-2xl` / 700; section title `--text-lg` / 600; body `--text-base`; table and helper text `--text-sm`; labels and badges `--text-xs`.
- Replace magic numbers in touched files with tokens as you go. Do not mass-rewrite files you are not otherwise changing.

## Step 3: Build the shell

Target layout:

```
+-----------+------------------------------------------+
| Sidebar   | Top bar: page title / filters / profile  |
| (fixed)   +------------------------------------------+
|  brand    |                                          |
|  nav      |  Content (max-width, centered, padded)   |
|  footer   |                                          |
+-----------+------------------------------------------+
```

1. **Sidebar component** (`components/AppSidebar.vue`):
   - Brand block at the top (company name, optional subtitle).
   - Vertical list of `<router-link>` items from the same routes and labels as the old nav. Keep i18n keys. If a label was hard-coded, add i18n keys for every locale the app ships.
   - Each item: 20px inline SVG icon + label. Icons are simple stroke icons (`stroke="currentColor"`, 1.75 width), never emojis.
   - Active item: soft primary background, primary text, 3px left accent bar. Use `aria-current="page"` (router-link adds it on exact match).
   - Optional group headings (small uppercase muted labels) when there are more than about 6 items.
   - Footer slot for the language switcher and profile menu if they lived in the old header and fit better there.
2. **Top bar** inside the main column: page-level controls only. Move the existing filter bar here or directly below it. Keep header-only widgets here if they do not fit the sidebar footer.
3. **Root component**: replace the vertical `.app` stack with a two-column layout.

```css
.app { display: grid; grid-template-columns: var(--sidebar-width) 1fr; min-height: 100vh; }
.sidebar { position: sticky; top: 0; height: 100vh; overflow-y: auto;
  background: var(--color-surface); border-right: 1px solid var(--color-border); }
.main-column { min-width: 0; display: flex; flex-direction: column; }
.main-content { width: 100%; max-width: var(--content-max); margin: 0 auto; padding: var(--space-6) var(--space-8); }
```

`min-width: 0` on the main column is required, otherwise wide tables push the page sideways.

4. **Fix coupled sticky offsets** found in Step 1. Anything with `top: <old header height>` must use the new top bar height (`var(--topbar-height)`) or `0`.
5. **Responsive behavior:**
   - At 1024px and below: optionally collapse to icon-only (`--sidebar-width-collapsed`) with labels hidden and `title`/tooltips on items.
   - At 768px and below: sidebar becomes an off-canvas drawer opened by a menu button in the top bar, with a backdrop. Close on route change, on backdrop click and on `Escape`.
   - Content padding drops to `--space-4`.
6. **Accessibility:** wrap the nav in `<nav aria-label="Main">`, visible `:focus-visible` rings on every interactive element, minimum 36px item height, text contrast at least 4.5:1, and the drawer button needs `aria-expanded` and `aria-controls`.

## Step 4: Polish shared components

Update the global styles so every view inherits the new look without per-view edits:

- **Cards:** surface background, 1px border, `--radius-lg`, `--shadow-sm`, header row with title left and actions right, divider under the header.
- **Stat tiles:** label (muted, `--text-sm`), large value (`--text-2xl`, 700), optional delta badge. Equal heights in a grid.
- **Tables:** sticky header row, muted uppercase `--text-xs` header text, row height around 48px, subtle row hover, right-aligned numeric columns, no heavy zebra striping, horizontal scroll container on small screens.
- **Badges:** pill shape, soft background plus darker text of the same hue (green, blue, yellow, red for status).
- **Buttons:** one primary style, one secondary (bordered), one ghost; consistent height (36px) and focus ring.
- **Forms:** consistent control height, border, focus ring and label spacing for inputs, selects and sliders.
- **Loading, empty and error states:** centered, muted, with a clear message; never a blank area.
- **Motion:** 150 to 200ms transitions on color, background and shadow only. Respect `prefers-reduced-motion`.

## Step 5: Apply to views

1. Make sure each view starts with the same page header block (title, optional one-line description, optional right-aligned actions) with consistent bottom margin.
2. Remove per-view wrapper padding and `max-width` that now duplicate the shell.
3. Replace hard-coded colors, font sizes and paddings in touched views with tokens. Keep scoped styles that are genuinely view-specific (chart layout and similar).
4. Check long content: wide tables, long labels and the Japanese or other long-text locales must not overflow the sidebar or cards.

## Step 6: Verify

1. `npm run build` succeeds with no new warnings.
2. Start the dev server and check every route at 1440px, 1024px and 390px wide: sidebar state, no horizontal page scroll, no overlapped sticky elements, modals and dropdowns layered above the sidebar.
3. Active nav state is correct on each route, including nested paths.
4. Keyboard: Tab reaches every nav item in order, focus rings are visible, `Escape` closes the mobile drawer.
5. Switch language and, if present, theme: no truncation or broken layout.
6. Compare with the Step 1 screenshots and confirm only layout and styling changed. Existing tests still pass.
7. If a browser tool is unavailable, say so explicitly. Never claim visual checks that were not run.

## Output

Finish with a short report: files changed, the tokens introduced, any hard-coded values you left alone on purpose, anything not verified, and any behavior you noticed that looked wrong but was out of scope.

## Common pitfalls

- Sticky elements still offset by the old header height, leaving a gap or hiding under the top bar.
- Forgetting `min-width: 0` on the main column, causing page-wide horizontal scroll.
- Sidebar `height: 100vh` without `overflow-y: auto`, hiding items on short screens.
- Mobile drawer that stays open after navigating.
- Dropdowns or modals with a lower `z-index` than the sidebar.
- Replacing colors wholesale instead of mapping to the existing palette.
- Adding an icon library for a handful of icons.
- Hard-coded nav labels that skip i18n.
