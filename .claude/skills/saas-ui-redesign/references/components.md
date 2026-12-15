# Component restyling reference

All values come from `assets/tokens.css`. Change appearance only; keep every binding and event as is.

## Sidebar

- Background `--color-surface`, right border `1px solid var(--color-border)`, `z-index: var(--z-sidebar)`.
- Brand row: height `--topbar-height`, padding `0 var(--space-5)`, bold `--text-lg`.
- Nav item: `display:flex; align-items:center; gap: var(--space-3); height: 40px; padding: 0 var(--space-3); border-radius: var(--radius-md); color: var(--color-text-muted); font-size: var(--text-sm); font-weight: 500`.
- Hover: background `--color-bg`, text `--color-text`. Active: background `--color-accent-tint`, text `--color-accent`.
- Icons 18px, `stroke: currentColor`, so they inherit the state color.
- Section label: `--text-xs`, uppercase, letter-spacing .06em, `--color-text-subtle`, padding `var(--space-4) var(--space-3) var(--space-2)`.
- Footer: top border, padding `--space-4`, holds profile menu and language switcher.

## Page header

Title `--text-xl` weight 600, optional muted subtitle `--text-sm`, actions right-aligned, bottom margin `--space-6`.

## Cards and stat tiles

- `background: var(--color-surface); border: 1px solid var(--color-border); border-radius: var(--radius-lg); padding: var(--space-5) or var(--space-6)`. Use `--shadow-sm` at most.
- Stat tile: muted label (`--text-sm`), large value (`--text-2xl`, weight 600), optional delta in a status color.
- Card grids: CSS Grid, `gap: var(--space-4)` or `var(--space-6)`, `repeat(auto-fit, minmax(240px, 1fr))` so they reflow without media queries.

## Tables

- Wrap in a card with `overflow-x: auto` so wide tables scroll inside the card, not the page.
- Header cells: `--text-xs`, uppercase, `--color-text-muted`, background `--color-bg`, padding `var(--space-3) var(--space-4)`.
- Body cells: padding `var(--space-3) var(--space-4)`, bottom border `--color-border`, no vertical borders.
- Row hover: `--color-bg`; clickable rows get `cursor: pointer`.
- Numeric columns right-aligned with `font-variant-numeric: tabular-nums`.

## Buttons

- Height 36px, padding `0 var(--space-4)`, radius `--radius-md`, `--text-sm`, weight 500, `transition: background var(--transition-fast)`.
- Primary: accent background, white text; hover `--color-accent-hover`.
- Secondary: surface background, `--color-border-strong` border; hover `--color-bg`.
- Ghost: transparent, muted text. Danger: `--color-danger` fill.
- Disabled: 50% opacity, `cursor: not-allowed`.

## Form controls

- Inputs and selects: height 36px, border `--color-border-strong`, radius `--radius-md`, padding `0 var(--space-3)`, `--text-sm`.
- Focus: border and ring in accent (use the global `:focus-visible` or `box-shadow: 0 0 0 3px var(--color-accent-tint)`).
- Labels: `--text-sm`, weight 500, `margin-bottom: var(--space-1)`.
- Filter bars: a single card-like strip with `gap: var(--space-3)`, wrapping on small screens.

## Badges and status pills

`display:inline-flex; padding: 2px var(--space-2); border-radius: var(--radius-full); font-size: var(--text-xs); font-weight: 500`. Pair each status with its tint background and strong text color (success, info, warning, danger). Keep the existing green/blue/yellow/red meaning if the app already encodes status that way.

## Modals and menus

- Backdrop `rgba(15, 23, 42, 0.5)`, `z-index: var(--z-modal)`.
- Panel: surface, `--radius-lg`, `--shadow-lg`, max-width 560-720px, header with bottom border, body padding `--space-6`, footer actions right-aligned with `gap: var(--space-2)`.
- Dropdown menus: surface, border, `--shadow-md`, radius `--radius-md`, items 36px tall with hover `--color-bg`.

## Charts, empty and loading states

- Recolor chart series from the token palette (accent first, then status colors) and align legend/label text to `--text-xs` muted. Do not change chart data logic.
- Empty state: centered muted text and one clear next action inside a card.
- Loading: a neutral skeleton block (`--color-border` background) or muted text; avoid layout jumps by reserving height.
