# Design tokens

Define these once on `:root` in the global stylesheet. Values below are a neutral slate-based default; when the app already has colors, substitute them (keep the token names so the rest of the skill still reads correctly).

## Deriving tokens from an existing app

1. Grep the codebase for the most common hex colors (`grep -rhoE '#[0-9a-fA-F]{6}' src | sort | uniq -c | sort -rn | head -20`).
2. Assign the most used dark color to `--color-text`, the mid gray to `--color-text-muted`, the lightest border gray to `--color-border`, the most used blue/brand color to `--color-primary`.
3. Keep the app's status colors (green/blue/yellow/red) as `--color-success/info/warning/danger`, adding a light tint of each for badge backgrounds.
4. Anything that matches no token is a candidate for cleanup in the views pass.

## Default token set

```css
:root {
  /* Color: neutrals (slate) */
  --color-bg: #f8fafc;            /* app background */
  --color-surface: #ffffff;       /* cards, sidebar, modals */
  --color-surface-muted: #f1f5f9; /* table headers, hover fills */
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-text-subtle: #94a3b8;

  /* Color: accent and status */
  --color-primary: #2563eb;
  --color-primary-hover: #1d4ed8;
  --color-primary-tint: #eff6ff;  /* active nav item, selected row */
  --color-success: #16a34a;  --color-success-tint: #dcfce7;
  --color-info:    #2563eb;  --color-info-tint:    #dbeafe;
  --color-warning: #ca8a04;  --color-warning-tint: #fef9c3;
  --color-danger:  #dc2626;  --color-danger-tint:  #fee2e2;

  /* Spacing: 4px grid */
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px; --space-4: 16px;
  --space-5: 24px; --space-6: 32px; --space-7: 48px;

  /* Radius */
  --radius-sm: 6px; --radius-md: 8px; --radius-lg: 12px; --radius-full: 999px;

  /* Shadow: keep them faint */
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);
  --shadow-lg: 0 12px 32px rgba(15, 23, 42, 0.16); /* modals, drawers */

  /* Typography */
  --font-sans: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  --text-xs: 12px; --text-sm: 13px; --text-base: 14px; --text-lg: 16px;
  --text-xl: 20px; --text-2xl: 24px;
  --leading-tight: 1.25; --leading-normal: 1.5;

  /* Layout */
  --sidebar-width: 240px;
  --topbar-height: 56px;
  --content-max-width: 1280px;

  /* Z-index scale */
  --z-topbar: 20; --z-sidebar: 30; --z-backdrop: 40; --z-drawer: 50; --z-modal: 60;
}
```

Dark sidebar variant (optional, if the user wants a stronger shell): add `--sidebar-bg: #0f172a; --sidebar-text: #cbd5e1; --sidebar-active-bg: rgba(255,255,255,0.08);` and use them only inside the sidebar.

## Usage conventions

- Cards: `background: var(--color-surface); border: 1px solid var(--color-border); border-radius: var(--radius-lg); padding: var(--space-5); box-shadow: var(--shadow-sm);`
- Page padding: `var(--space-5)` on desktop, `var(--space-4)` on mobile. Gap between stacked cards: `var(--space-5)`.
- Tables: header on `--color-surface-muted`, `--text-xs` uppercase muted labels, rows 44-48px tall, `font-variant-numeric: tabular-nums` on number columns, right-aligned numerics.
- Buttons: 36px tall, `--radius-md`, primary filled with `--color-primary`, secondary with a border; visible `:focus-visible` ring using `outline: 2px solid var(--color-primary); outline-offset: 2px;`.
- Badges: `--radius-full`, `--text-xs`, tint background with the matching strong text color.
- Inputs and selects: 36px tall, `--color-border`, focus ring as for buttons.
- Use `rem`/token values rather than ad-hoc pixels so spacing stays on the scale.

## Tailwind or component libraries

If the project uses Tailwind, put the same values in `tailwind.config` (`theme.extend`) and use utility classes; if it uses a component library, set that library's theme variables instead of writing parallel CSS. Do not mix a second styling system into the project.
