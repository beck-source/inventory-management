# Design Tokens

Create `src/styles/tokens.css` and import it once in `main.js` (`import './styles/tokens.css'`). All components and global styles consume these variables; avoid raw hex and raw rem values elsewhere.

Adapt the accent and neutral values to the app's existing palette (project CLAUDE.md wins). The defaults below are a slate neutral scale with a blue accent.

```css
:root {
  /* Spacing: 4px base scale. Use these for all padding, margin, and gap. */
  --space-1: 0.25rem;  /* 4  */
  --space-2: 0.5rem;   /* 8  */
  --space-3: 0.75rem;  /* 12 */
  --space-4: 1rem;     /* 16 */
  --space-5: 1.25rem;  /* 20 */
  --space-6: 1.5rem;   /* 24 */
  --space-8: 2rem;     /* 32 */
  --space-10: 2.5rem;  /* 40 */

  /* Radius */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-full: 9999px;

  /* Type scale */
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --text-xs: 0.75rem;
  --text-sm: 0.875rem;
  --text-base: 0.938rem;
  --text-lg: 1.125rem;
  --text-xl: 1.5rem;
  --text-2xl: 1.875rem;

  /* Layout */
  --sidebar-w: 240px;
  --sidebar-w-collapsed: 64px;
  --content-max: 1600px;
  --transition: 150ms ease;

  /* Light theme colors */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-surface-muted: #f1f5f9;
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-accent: #2563eb;
  --color-accent-soft: #eff6ff;

  /* Status: green / blue / yellow / red (foreground on soft background) */
  --color-success: #059669;  --color-success-soft: #d1fae5;
  --color-info: #2563eb;     --color-info-soft: #dbeafe;
  --color-warning: #b45309;  --color-warning-soft: #fef3c7;
  --color-danger: #dc2626;   --color-danger-soft: #fee2e2;

  /* Sidebar (kept as separate tokens so it can differ from the page) */
  --sidebar-bg: #ffffff;
  --sidebar-border: var(--color-border);
  --sidebar-item-hover: var(--color-surface-muted);
  --sidebar-item-active-bg: var(--color-accent-soft);
  --sidebar-item-active-fg: var(--color-accent);

  /* Elevation */
  --shadow-sm: 0 1px 2px rgb(15 23 42 / 0.05);
  --shadow-md: 0 4px 12px rgb(15 23 42 / 0.08);
  --shadow-lg: 0 12px 32px rgb(15 23 42 / 0.16);
  --focus-ring: 0 0 0 3px rgb(37 99 235 / 0.35);
}

/* Dark theme: applied via data-theme on <html>. See useTheme in sidebar-layout.md. */
[data-theme='dark'] {
  --color-bg: #0b1120;
  --color-surface: #111a2e;
  --color-surface-muted: #1a2540;
  --color-border: #243049;
  --color-border-strong: #334155;
  --color-text: #e2e8f0;
  --color-text-muted: #94a3b8;
  --color-accent: #60a5fa;
  --color-accent-soft: #172554;

  --color-success: #34d399;  --color-success-soft: #064e3b;
  --color-info: #60a5fa;     --color-info-soft: #1e3a8a;
  --color-warning: #fbbf24;  --color-warning-soft: #78350f;
  --color-danger: #f87171;   --color-danger-soft: #7f1d1d;

  --sidebar-bg: #0e1627;
  --shadow-sm: 0 1px 2px rgb(0 0 0 / 0.4);
  --shadow-md: 0 4px 12px rgb(0 0 0 / 0.45);
  --shadow-lg: 0 12px 32px rgb(0 0 0 / 0.6);
  --focus-ring: 0 0 0 3px rgb(96 165 250 / 0.45);
}

/* Reduced motion: keep layout changes but drop animation. */
@media (prefers-reduced-motion: reduce) {
  :root { --transition: 0ms; }
}
```

## Usage conventions
- Spacing: `padding: var(--space-5)`, `gap: var(--space-4)`. Page content padding `--space-6` (`--space-4` on mobile).
- Cards: `background: var(--color-surface); border: 1px solid var(--color-border); border-radius: var(--radius-lg); padding: var(--space-5)`.
- Badges: `background: var(--color-<status>-soft); color: var(--color-<status>)`.
- Tables: header `--text-xs` uppercase muted; row padding `--space-2 --space-3`; hover `--color-surface-muted`.
- Focus: `:focus-visible { outline: none; box-shadow: var(--focus-ring); }`.
- Migration: when replacing existing hex values, map to the nearest token. Check any hard-coded dark-incompatible colors (white backgrounds, `#fff` text) and replace with tokens, otherwise dark mode will break. SVG charts: use `currentColor` or token variables for strokes, fills, and gridlines.
