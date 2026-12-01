<template>
  <aside id="app-sidebar" class="sidebar" :class="{ open, collapsed }" aria-label="Primary">
    <div class="sidebar-brand">
      <!-- Compact mark, only visible in the collapsed desktop rail -->
      <span class="brand-mark" aria-hidden="true">{{ brandInitial }}</span>
      <span class="brand-name">{{ t('nav.companyName') }}</span>
      <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
    </div>

    <nav class="sidebar-nav">
      <router-link
        v-for="item in items"
        :key="item.path"
        :to="item.path"
        class="nav-item"
        :data-tooltip="collapsed ? item.label : null"
        @click="$emit('close')"
      >
        <svg
          class="nav-icon"
          viewBox="0 0 24 24"
          width="18"
          height="18"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path :d="item.icon" />
        </svg>
        <span class="nav-label">{{ item.label }}</span>
      </router-link>
    </nav>

    <!-- Desktop-only collapse toggle (hidden at <=900px where the drawer is used) -->
    <button
      type="button"
      class="collapse-toggle"
      :aria-label="toggleLabel"
      :title="toggleLabel"
      :aria-expanded="!collapsed"
      aria-controls="app-sidebar"
      @click="$emit('toggle')"
    >
      <svg
        class="nav-icon"
        viewBox="0 0 24 24"
        width="18"
        height="18"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path :d="collapsed ? 'M9 6l6 6-6 6' : 'M15 6l-6 6 6 6'" />
      </svg>
      <span class="toggle-label">{{ toggleLabel }}</span>
    </button>

    <div class="sidebar-footer">
      <slot name="footer"></slot>
    </div>
  </aside>
  <div v-if="open" class="sidebar-scrim" @click="$emit('close')"></div>
</template>

<script>
import { computed } from 'vue'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Sidebar',
  props: {
    open: {
      type: Boolean,
      default: false
    },
    collapsed: {
      type: Boolean,
      default: false
    }
  },
  emits: ['close', 'toggle'],
  setup(props) {
    const { t } = useI18n()

    // First character of the company name (Array.from keeps multi-byte characters intact)
    const brandInitial = computed(() => Array.from(t('nav.companyName'))[0] || '')
    const toggleLabel = computed(() =>
      props.collapsed ? t('nav.expandSidebar') : t('nav.collapseSidebar')
    )

    // Labels are computed so they react to locale changes; 'Reports' is hard-coded in the original nav
    const items = computed(() => [
      { path: '/', label: t('nav.overview'), icon: 'M3 3h7v9H3zM14 3h7v5h-7zM14 12h7v9h-7zM3 16h7v5H3z' },
      { path: '/inventory', label: t('nav.inventory'), icon: 'M21 8l-9-5-9 5v8l9 5 9-5V8zM3 8l9 5 9-5M12 13v8' },
      { path: '/orders', label: t('nav.orders'), icon: 'M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01' },
      { path: '/spending', label: t('nav.finance'), icon: 'M3 7h18v12H3zM3 7l2-3h14l2 3M16 13h2' },
      { path: '/demand', label: t('nav.demandForecast'), icon: 'M3 3v18h18M7 15l4-4 3 3 5-6' },
      { path: '/reports', label: 'Reports', icon: 'M14 3H6a1 1 0 00-1 1v16a1 1 0 001 1h12a1 1 0 001-1V8l-5-5zM14 3v5h5M9 13h6M9 17h6' }
    ])

    return {
      t,
      items,
      brandInitial,
      toggleLabel
    }
  }
}
</script>

<style scoped>
.sidebar {
  position: fixed;
  inset: 0 auto 0 0;
  width: var(--sidebar-width);
  display: flex;
  flex-direction: column;
  background: var(--sidebar-bg);
  border-right: 1px solid var(--sidebar-border);
  padding: var(--space-4) var(--space-3);
  /* Above the scrim (30) and page content; below nothing else in the app shell */
  z-index: 40;
}

.sidebar-brand {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-2) var(--space-3) var(--space-5);
  color: var(--sidebar-text-active);
}

.brand-name {
  font-size: var(--text-lg);
  font-weight: var(--weight-semibold);
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.brand-subtitle {
  font-size: var(--text-xs);
  color: var(--sidebar-text);
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  flex: 1;
  overflow-y: auto;
}

.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  color: var(--sidebar-text);
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  text-decoration: none;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.nav-item:hover {
  background: var(--sidebar-item-hover);
  color: var(--sidebar-text-active);
}

.nav-item.router-link-exact-active {
  background: var(--sidebar-item-active);
  color: var(--sidebar-text-active);
}

/* Accent indicator bar on the active item (raw accent is readable on the dark sidebar) */
.nav-item.router-link-exact-active::before {
  content: '';
  position: absolute;
  left: 0;
  top: var(--space-2);
  bottom: var(--space-2);
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--accent);
}

.nav-item.router-link-exact-active .nav-icon {
  color: var(--accent);
}

.nav-icon {
  flex-shrink: 0;
}

.brand-mark {
  display: none;
}

.collapse-toggle {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  width: 100%;
  margin-bottom: var(--space-2);
  padding: var(--space-2) var(--space-3);
  background: transparent;
  border: none;
  border-radius: var(--radius-md);
  color: var(--sidebar-text);
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  cursor: pointer;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.collapse-toggle:hover {
  background: var(--sidebar-item-hover);
  color: var(--sidebar-text-active);
}

.sidebar-footer {
  padding-top: var(--space-3);
  border-top: 1px solid var(--sidebar-border);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.sidebar-scrim {
  display: none;
}

/* Collapsed icons-only rail: desktop only, so the <=900px drawer never changes */
@media (min-width: 901px) {
  .sidebar {
    transition: width 0.2s ease;
  }

  .sidebar.collapsed {
    width: var(--sidebar-width-collapsed);
    padding-left: var(--space-2);
    padding-right: var(--space-2);
  }

  .sidebar.collapsed .sidebar-brand {
    align-items: center;
    padding: var(--space-2) 0 var(--space-5);
  }

  .sidebar.collapsed .brand-name,
  .sidebar.collapsed .brand-subtitle,
  .sidebar.collapsed .toggle-label {
    display: none;
  }

  .sidebar.collapsed .brand-mark {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 36px;
    height: 36px;
    border-radius: var(--radius-md);
    background: var(--accent);
    color: var(--accent-contrast);
    font-size: var(--text-lg);
    font-weight: var(--weight-semibold);
    line-height: 1;
  }

  /* overflow-y:auto would clip the tooltips that stick out to the right of the rail */
  .sidebar.collapsed .sidebar-nav {
    overflow: visible;
  }

  .sidebar.collapsed .nav-item,
  .sidebar.collapsed .collapse-toggle {
    justify-content: center;
    padding-left: 0;
    padding-right: 0;
  }

  /* Visually hidden but still read by screen readers (keeps the accessible name) */
  .sidebar.collapsed .nav-label {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip: rect(0 0 0 0);
    white-space: nowrap;
  }

  /* CSS tooltip, fed by data-tooltip (only set while collapsed). Not `title`, which would add a second native tooltip */
  .sidebar.collapsed .nav-item::after {
    content: attr(data-tooltip);
    position: absolute;
    left: calc(100% + var(--space-2));
    top: 50%;
    transform: translateY(-50%);
    padding: var(--space-1) var(--space-2);
    background: var(--sidebar-bg);
    border: 1px solid var(--sidebar-border);
    border-radius: var(--radius-sm);
    color: var(--sidebar-text-active);
    font-size: var(--text-xs);
    white-space: nowrap;
    box-shadow: var(--shadow-md);
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.15s ease;
    z-index: 60;
  }

  .sidebar.collapsed .nav-item:hover::after,
  .sidebar.collapsed .nav-item:focus-visible::after {
    opacity: 1;
  }
}

@media (prefers-reduced-motion: reduce) {
  .sidebar {
    transition: none;
  }
}

@media (max-width: 900px) {
  .collapse-toggle {
    display: none;
  }

  .sidebar {
    transform: translateX(-100%);
    transition: transform 0.2s ease;
    box-shadow: var(--shadow-md);
  }

  .sidebar.open {
    transform: none;
  }

  .sidebar-scrim {
    display: block;
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.4);
    z-index: 30;
  }
}
</style>
