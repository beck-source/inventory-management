# Default design tokens

Start from these and swap the colors for the app's existing palette. Values are deliberately few: a small scale is what makes a UI look consistent.

```css
:root {
  /* Spacing: 4px base. Use only these for padding, margin and gap. */
  --space-1: 0.25rem;  /*  4 */
  --space-2: 0.5rem;   /*  8 */
  --space-3: 0.75rem;  /* 12 */
  --space-4: 1rem;     /* 16 */
  --space-5: 1.25rem;  /* 20 */
  --space-6: 1.5rem;   /* 24 */
  --space-8: 2rem;     /* 32 */
  --space-10: 2.5rem;  /* 40 */

  /* Type scale */
  --text-xs: 0.75rem;   --text-sm: 0.875rem;  --text-base: 0.9375rem;
  --text-lg: 1.125rem;  --text-xl: 1.375rem;  --text-2xl: 1.75rem;
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;

  /* Neutrals (slate) */
  --bg-app: #f8fafc;       --bg-surface: #ffffff;   --bg-sidebar: #0f172a;
  --border: #e2e8f0;       --border-strong: #cbd5e1;
  --text: #0f172a;         --text-muted: #64748b;   --text-subtle: #94a3b8;

  /* Brand + semantic */
  --accent: #2563eb;       --accent-soft: #eff6ff;
  --success: #16a34a;      --warning: #d97706;      --danger: #dc2626;      --info: #2563eb;

  /* Shape and depth */
  --radius-sm: 6px;  --radius-md: 8px;  --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);

  /* Layout */
  --sidebar-width: 15rem;
  --content-max: 90rem;
  --focus-ring: 0 0 0 3px rgba(37, 99, 235, 0.35);
}
```

## Choices worth knowing

- **Sidebar color**: a dark sidebar (`--bg-sidebar`) against a light content area is the classic SaaS look and gives the nav clear separation; a white sidebar with a right border is the quieter alternative. Pick one per app and make the active item clearly visible in it (on dark: a lighter tinted background and white text; on light: `--accent-soft` with `--accent` text).
- **Page rhythm**: `--space-6` between page header and content, `--space-6` between cards, `--space-5` or `--space-6` inside cards. Choosing the numbers matters less than using the same ones everywhere.
- **Numbers**: `font-variant-numeric: tabular-nums` on table cells and stat values keeps columns aligned.
- **Motion**: transitions of 120 to 200ms on color, background and shadow only. Respect `prefers-reduced-motion`.
- **Touch targets**: nav items and buttons at least 36px tall on desktop, 44px on mobile.
- **Contrast**: muted text on white must stay at or above 4.5:1; `#64748b` on white passes, `#94a3b8` does not, so reserve `--text-subtle` for decorative or disabled text.
