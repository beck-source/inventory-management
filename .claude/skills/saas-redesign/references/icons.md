# Inline SVG Icons

No icon libraries. Use one small `Icon.vue` with a path map. Icons are 24x24 viewBox, stroke-based, `currentColor`, rendered at 20px. Never use emoji as icons.

```vue
<!-- components/Icon.vue -->
<template>
  <svg class="icon" :width="size" :height="size" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"
    aria-hidden="true" focusable="false">
    <path v-for="(d, i) in paths" :key="i" :d="d" />
  </svg>
</template>

<script>
import { computed } from 'vue'

// Each icon is a list of path strings. Add new icons here, not inline in views.
const ICONS = {
  dashboard: ['M3 3h7v9H3z', 'M14 3h7v5h-7z', 'M14 12h7v9h-7z', 'M3 16h7v5H3z'],
  inventory: ['M21 8l-9-5-9 5 9 5 9-5z', 'M3 8v8l9 5 9-5V8', 'M12 13v8'],
  orders: ['M6 2h12v20l-3-2-3 2-3-2-3 2V2z', 'M9 8h6', 'M9 12h6'],
  finance: ['M12 2v20', 'M17 6H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6'],
  forecast: ['M3 17l6-6 4 4 8-8', 'M15 7h6v6'],
  reports: ['M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z', 'M14 2v6h6', 'M8 13h8', 'M8 17h5'],
  menu: ['M4 6h16', 'M4 12h16', 'M4 18h16'],
  close: ['M6 6l12 12', 'M18 6L6 18'],
  chevronLeft: ['M15 18l-6-6 6-6'],
  chevronRight: ['M9 18l6-6-6-6'],
  sun: ['M12 3v2', 'M12 19v2', 'M3 12h2', 'M19 12h2', 'M5.6 5.6l1.4 1.4', 'M17 17l1.4 1.4', 'M5.6 18.4L7 17', 'M17 7l1.4-1.4', 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z'],
  moon: ['M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z'],
  user: ['M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2', 'M12 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8z'],
  globe: ['M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20z', 'M2 12h20', 'M12 2a15 15 0 0 1 0 20 15 15 0 0 1 0-20z']
}

export default {
  name: 'Icon',
  props: {
    name: { type: String, required: true },
    size: { type: [Number, String], default: 20 }
  },
  setup(props) {
    // Unknown names render nothing rather than throwing, so a typo never breaks the shell.
    const paths = computed(() => ICONS[props.name] || [])
    return { paths }
  }
}
</script>
```

## Guidance
- Pick icons by meaning to the route (dashboard/overview, inventory, orders, finance, forecast, reports). Add paths for new routes in the same map.
- Decorative icons stay `aria-hidden`. If an icon is the only content of a button, put `aria-label` on the button.
- Icon-only controls (collapse, theme toggle, menu) share an `.icon-btn` class: 36px square, `--radius-md`, muted color, hover `--sidebar-item-hover`.
- These paths are simple outline shapes; if one looks off at 20px, adjust it in the map rather than overriding in a view.
