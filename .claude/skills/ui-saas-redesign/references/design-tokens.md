# Design Tokens

Tokens are CSS custom properties on `:root`. Put them in the app's global stylesheet, above the first rule. The values below preserve the palette the inventory app already uses, so the redesign changes structure and spacing, not the brand look.

## Colors

### Neutrals (slate)

```css
:root {
  --color-bg: #f8fafc;            /* app background */
  --color-surface: #ffffff;       /* cards, sidebar, tables */
  --color-surface-muted: #f8fafc; /* table headers, hover rows */
  --color-border: #e2e8f0;        /* default borders */
  --color-border-subtle: #f1f5f9; /* row dividers */
  --color-border-strong: #cbd5e1; /* hover borders */

  --color-text: #1e293b;          /* body text */
  --color-text-strong: #0f172a;   /* headings, values */
  --color-text-secondary: #334155;
  --color-text-muted: #64748b;    /* labels, descriptions */
  --color-text-subtle: #475569;   /* table header text */
}
```

### Accent

```css
:root {
  --color-accent: #2563eb;
  --color-accent-hover: #1d4ed8;
  --color-accent-soft: #eff6ff;   /* active nav background */
  --color-accent-text: #1e40af;
}
```

### Status

Each status has a strong color (for values and text), a soft background, and a dark text color for badges.

```css
:root {
  --color-success: #059669;
  --color-success-soft: #d1fae5;
  --color-success-text: #065f46;

  --color-warning: #ea580c;
  --color-warning-soft: #fed7aa;
  --color-warning-text: #92400e;

  --color-danger: #dc2626;
  --color-danger-soft: #fecaca;
  --color-danger-text: #991b1b;

  --color-info: #2563eb;
  --color-info-soft: #dbeafe;
  --color-info-text: #1e40af;
}
```

Status colors map to meaning, not decoration: green for healthy or delivered, blue for in progress or informational, yellow/orange for needs attention, red for critical or backordered.

### Sidebar

```css
:root {
  --sidebar-bg: #ffffff;
  --sidebar-text: #64748b;
  --sidebar-text-hover: #0f172a;
  --sidebar-hover-bg: #f1f5f9;
  --sidebar-active-text: #2563eb;
  --sidebar-active-bg: #eff6ff;
}
```

## Spacing

Use a 4px base scale. Only these values should appear in new CSS.

```css
:root {
  --space-1: 0.25rem;  /* 4px */
  --space-2: 0.5rem;   /* 8px */
  --space-3: 0.75rem;  /* 12px */
  --space-4: 1rem;     /* 16px */
  --space-5: 1.25rem;  /* 20px */
  --space-6: 1.5rem;   /* 24px */
  --space-8: 2rem;     /* 32px */
  --space-10: 2.5rem;  /* 40px */
}
```

### Off-scale values to normalize

Existing code uses values that do not sit on the scale. Snap them as follows:

| Existing | Snap to | Reason |
|---|---|---|
| `0.375rem` (6px) | `--space-2` (8px) or `--space-1` (4px) | Choose by context |
| `0.625rem` (10px) | `--space-3` (12px) | Nearest grid step |
| `0.875rem` (14px) | `--space-4` (16px) | Nearest grid step |
| `1.125rem` (18px) | `--space-5` (20px) | Nearest grid step |

Use the nearest step unless the element is visually tight, such as a badge, where the smaller step keeps the layout.

## Typography

```css
:root {
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;

  --text-xs: 0.75rem;    /* 12px: table headers, badges */
  --text-sm: 0.875rem;   /* 14px: table cells, labels */
  --text-base: 0.938rem; /* 15px: body, descriptions */
  --text-md: 1.125rem;   /* 18px: card titles */
  --text-xl: 1.875rem;   /* 30px: page titles */
  --text-2xl: 2.25rem;   /* 36px: stat values */

  --weight-regular: 400;
  --weight-medium: 500;
  --weight-semibold: 600;
  --weight-bold: 700;

  --tracking-tight: -0.025em; /* headings */
  --tracking-caps: 0.05em;    /* uppercase labels */
}
```

Uppercase labels (`.stat-label`, table headers) use `--text-xs` or `--text-sm` with `--tracking-caps`. Headings use `--tracking-tight`.

## Radius, Shadow, Layout

```css
:root {
  --radius-sm: 6px;   /* buttons, badges, nav items */
  --radius-md: 8px;   /* alerts, inputs */
  --radius-lg: 10px;  /* cards */

  --shadow-sm: 0 1px 2px 0 rgba(15, 23, 42, 0.05);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.06); /* hover on stat cards */

  --sidebar-width: 240px;
  --sidebar-rail-width: 72px;
  --content-max-width: 1600px;
  --header-height: 64px;
}
```

## Naming

- Prefix colors with `--color-`, spacing with `--space-`, text with `--text-`, radius with `--radius-`, shadow with `--shadow-`.
- Use semantic roles (`--color-text-muted`), not descriptive colors (`--slate-500`). This lets a theme change the roles without touching components.

## Dark Mode

Not in scope for this skill. If added later, redefine the same role names under `:root[data-theme="dark"]`. Do not create a second set of names.
