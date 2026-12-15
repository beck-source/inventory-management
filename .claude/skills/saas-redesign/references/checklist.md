# Migration and Verification Checklist

## Global styles
- [ ] `tokens.css` imported once in the entry file; no duplicate `:root` variable definitions elsewhere.
- [ ] `body` uses `--font-sans`, `--color-bg`, `--color-text`.
- [ ] Old `.top-nav`, `.nav-container`, `.nav-tabs`, and `.logo` rules removed (confirm no component still uses them with grep).
- [ ] Shared classes (`.card`, `.stat-card`, `.badge.*`, `table`, `.loading`, `.error`, `.page-header`) use tokens only.
- [ ] `:focus-visible` ring defined globally.

## Per view
- [ ] Page header follows one pattern (title `--text-2xl`, muted subtitle, `--space-6` below).
- [ ] Section gaps and card padding come from `--space-*`; no leftover ad hoc rem or px values for spacing.
- [ ] Grids use `gap: var(--space-4)` or `--space-5`, consistent across views.
- [ ] Tables: consistent header style, row padding, hover, numeric columns right-aligned, horizontal scroll contained inside the card.
- [ ] Status colors use `--color-<status>` / `-soft` tokens.
- [ ] Hardcoded `#fff`, `white`, and light-gray hex values replaced (search `#fff`, `white`, `#f8fafc`, `#e2e8f0`, `#0f172a`, `#64748b` in scoped styles).
- [ ] SVG charts: strokes, fills, gridlines, and text use tokens or `currentColor`; legible in dark mode.
- [ ] Modals and popovers: surface, border, shadow, and backdrop use tokens; z-index sits above the sidebar (sidebar 50, drawer backdrop 40, modals 100+).
- [ ] Empty, loading, and error states styled consistently.

## Shell behavior
- [ ] Active item correct on every route; `/` is not active on other routes.
- [ ] Collapse state and theme persist across reload.
- [ ] No flash of wrong theme on load.
- [ ] Drawer: opens from menu button, closes on backdrop click, Esc, link click, and route change.
- [ ] Header actions (profile, language, theme) all reachable and not clipped in the sidebar footer.

## Verification run
1. Build passes with no new warnings.
2. Screenshots per route: 1440px expanded, 1440px collapsed, 390px closed and open drawer; light and dark.
3. Browser console shows no errors or Vue warnings.
4. No horizontal page scroll at 390px and at 1024px.
5. Keyboard walk-through: Tab reaches every nav item, footer control, and the main content; focus ring always visible.
6. Contrast spot-check: muted text on surface, active nav item, and badges in both themes.
7. Final summary states what was verified and what was not.
