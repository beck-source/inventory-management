// Single source for the sidebar links and the topbar breadcrumb.
// `icon` holds SVG path data drawn on a 24x24 stroke grid.
// The first group has no heading: it would only repeat its single "Overview" link.
export const navGroups = [
  {
    id: 'overview',
    labelKey: null,
    items: [
      { to: '/', labelKey: 'nav.overview', icon: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z' }
    ]
  },
  {
    id: 'operations',
    labelKey: 'nav.groups.operations',
    items: [
      { to: '/inventory', labelKey: 'nav.inventory', icon: 'M12 3l8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9' },
      { to: '/orders', labelKey: 'nav.orders', icon: 'M9 4h6v3H9zM9 5.5H6V21h12V5.5h-3M9 12h6M9 16h6' },
      { to: '/restocking', labelKey: 'nav.restocking', icon: 'M20 11a8 8 0 00-14-4.5L4 9M4 4v5h5M4 13a8 8 0 0014 4.5l2-2.5M20 20v-5h-5' }
    ]
  },
  {
    id: 'planning',
    labelKey: 'nav.groups.planning',
    items: [
      { to: '/demand', labelKey: 'nav.demandForecast', icon: 'M3 17l6-6 4 4 8-8M15 7h6v6' },
      { to: '/reports', labelKey: 'nav.reports', icon: 'M5 21V11M12 21V4M19 21v-7M3 21h18' }
    ]
  },
  {
    id: 'finance',
    labelKey: 'nav.groups.finance',
    items: [
      { to: '/spending', labelKey: 'nav.finance', icon: 'M12 3v18M17 6.5H9.5a3 3 0 000 6h5a3 3 0 010 6H6' }
    ]
  }
]

// Prefix match so sub-routes keep their parent highlighted; "/" must match exactly.
export function isNavActive(path, to) {
  if (to === '/') return path === '/'
  return path === to || path.startsWith(`${to}/`)
}
