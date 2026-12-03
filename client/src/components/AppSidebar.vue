<template>
  <aside
    id="app-sidebar"
    class="sidebar"
    :class="{ open }"
    :aria-label="t('nav.companyName')"
  >
    <div class="sidebar-brand">
      <div class="brand-mark" aria-hidden="true">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z" />
          <path d="M12 12l8-4.5M12 12v9M12 12L4 7.5" />
        </svg>
      </div>
      <div class="brand-text">
        <span class="brand-name">{{ t('nav.companyName') }}</span>
        <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
      </div>
      <button
        type="button"
        class="sidebar-close"
        :aria-label="closeLabel"
        @click="$emit('close')"
      >
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true">
          <path d="M6 6l12 12M18 6L6 18" />
        </svg>
      </button>
    </div>

    <nav class="sidebar-nav" aria-label="Main">
      <ul>
        <li v-for="item in navItems" :key="item.to">
          <router-link
            :to="item.to"
            class="nav-item"
            :class="{ active: isActive(item.to) }"
            :aria-current="isActive(item.to) ? 'page' : undefined"
            :title="t(item.label)"
          >
            <svg
              class="nav-icon"
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.75"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path v-for="d in item.icon" :key="d" :d="d" />
            </svg>
            <span class="nav-label">{{ t(item.label) }}</span>
          </router-link>
        </li>
      </ul>
    </nav>

    <div class="sidebar-footer">
      <LanguageSwitcher />
      <ProfileMenu
        @show-profile-details="$emit('show-profile-details')"
        @show-tasks="$emit('show-tasks')"
      />
    </div>
  </aside>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from '../composables/useI18n'
import LanguageSwitcher from './LanguageSwitcher.vue'
import ProfileMenu from './ProfileMenu.vue'

defineProps({
  open: { type: Boolean, default: false }
})
defineEmits(['close', 'show-profile-details', 'show-tasks'])

const route = useRoute()
const { t, currentLocale } = useI18n()

const closeLabel = computed(() => (currentLocale.value === 'ja' ? 'メニューを閉じる' : 'Close menu'))

const navItems = [
  {
    to: '/',
    label: 'nav.overview',
    icon: ['M3 3h7v9H3z', 'M14 3h7v5h-7z', 'M14 12h7v9h-7z', 'M3 16h7v5H3z']
  },
  {
    to: '/inventory',
    label: 'nav.inventory',
    icon: ['M21 8l-9-5-9 5 9 5 9-5z', 'M3 8v8l9 5 9-5V8', 'M12 13v8']
  },
  {
    to: '/orders',
    label: 'nav.orders',
    icon: ['M9 3h6l1 2h3v16H5V5h3l1-2z', 'M9 11h6', 'M9 15h6']
  },
  {
    to: '/spending',
    label: 'nav.finance',
    icon: ['M12 2v20', 'M17 6H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6']
  },
  {
    to: '/demand',
    label: 'nav.demandForecast',
    icon: ['M3 17l6-6 4 4 8-8', 'M15 7h6v6']
  },
  {
    to: '/restocking',
    label: 'nav.restocking',
    icon: ['M21 12a9 9 0 1 1-3-6.7', 'M21 4v5h-5']
  },
  {
    to: '/reports',
    label: 'nav.reports',
    icon: ['M4 20V10', 'M10 20V4', 'M16 20v-7', 'M22 20H2']
  }
]

const isActive = (to) => {
  if (to === '/') return route.path === '/'
  return route.path === to || route.path.startsWith(to + '/')
}
</script>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  z-index: var(--z-sidebar);
  min-width: 0;
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: var(--topbar-height);
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--color-border);
  flex-shrink: 0;
}

.brand-mark {
  width: 32px;
  height: 32px;
  border-radius: var(--radius-md);
  background: var(--color-primary);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
}

.brand-name {
  font-size: var(--text-sm);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-subtitle {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-close {
  display: none;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: none;
  background: none;
  color: var(--color-text-muted);
  border-radius: var(--radius-sm);
  cursor: pointer;
  flex-shrink: 0;
}

.sidebar-close:hover {
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.sidebar-nav {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-4) var(--space-3);
  min-height: 0;
}

.sidebar-nav ul {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: 40px;
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-text-muted);
  font-size: var(--text-sm);
  font-weight: 500;
  text-decoration: none;
  transition: background-color var(--transition), color var(--transition);
}

.nav-item:hover {
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.nav-item.active {
  background: var(--color-primary-soft);
  color: var(--color-primary);
  font-weight: 600;
}

.nav-item.active::before {
  content: '';
  position: absolute;
  left: calc(-1 * var(--space-3));
  top: 6px;
  bottom: 6px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--color-primary);
}

.nav-icon {
  flex-shrink: 0;
}

.nav-label {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sidebar-footer {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3);
  border-top: 1px solid var(--color-border);
}

/* Footer widgets: stretch to sidebar width and open their dropdowns upward */
.sidebar-footer :deep(.language-button),
.sidebar-footer :deep(.profile-button) {
  width: 100%;
  min-height: 40px;
}

.sidebar-footer :deep(.language-label),
.sidebar-footer :deep(.profile-name) {
  flex: 1;
  text-align: left;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sidebar-footer :deep(.dropdown-menu) {
  top: auto;
  bottom: calc(100% + var(--space-2));
  left: 0;
  right: auto;
  z-index: var(--z-dropdown);
}

.sidebar-footer :deep(.profile-menu .dropdown-menu) {
  min-width: 260px;
  max-width: calc(100vw - 2 * var(--space-4));
}

/* Collapsed rail: 769px to 1024px */
@media (max-width: 1024px) and (min-width: 769px) {
  .sidebar-brand {
    justify-content: center;
    padding: 0;
  }

  .brand-text,
  .nav-label,
  .sidebar-footer :deep(.language-label),
  .sidebar-footer :deep(.profile-name),
  .sidebar-footer :deep(.chevron) {
    display: none;
  }

  .sidebar-nav {
    padding: var(--space-4) var(--space-2);
  }

  .nav-item {
    justify-content: center;
    padding: var(--space-2);
  }

  .nav-item.active::before {
    left: calc(-1 * var(--space-2));
  }

  .sidebar-footer {
    padding: var(--space-2);
    align-items: center;
  }

  .sidebar-footer :deep(.language-button),
  .sidebar-footer :deep(.profile-button) {
    justify-content: center;
    padding: var(--space-2);
  }
}

/* Off-canvas drawer: 768px and below */
@media (max-width: 768px) {
  .sidebar {
    position: fixed;
    left: 0;
    top: 0;
    bottom: 0;
    width: min(var(--sidebar-width), 85vw);
    transform: translateX(-100%);
    visibility: hidden;
    transition: transform 200ms ease, visibility 0s linear 200ms;
    z-index: var(--z-drawer);
    box-shadow: var(--shadow-lg);
  }

  .sidebar.open {
    transform: translateX(0);
    visibility: visible;
    transition: transform 200ms ease, visibility 0s;
  }

  .sidebar-close {
    display: flex;
  }
}

@media (prefers-reduced-motion: reduce) {
  .sidebar,
  .sidebar.open {
    transition: none;
  }
}
</style>
