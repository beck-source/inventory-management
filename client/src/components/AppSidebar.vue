<template>
  <aside
    id="app-sidebar"
    ref="root"
    class="sidebar"
    :class="{ collapsed, drawer: isDrawer, open }"
    :aria-label="t('nav.mainNavigation')"
    :role="isDrawer && open ? 'dialog' : null"
    :aria-modal="isDrawer && open ? 'true' : null"
    @keydown="trapFocus"
  >
    <div class="brand" :title="collapsed ? t('nav.companyName') : null">
      <span class="brand-mark" aria-hidden="true">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round">
          <path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z" />
          <path d="M4 7.5l8 4.5 8-4.5M12 12v9" />
        </svg>
      </span>
      <div v-if="!collapsed" class="brand-text">
        <span class="brand-name">{{ t('nav.companyName') }}</span>
        <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
      </div>
      <button
        v-if="isDrawer"
        type="button"
        class="icon-button close-button"
        :aria-label="t('nav.closeMenu')"
        @click="$emit('close')"
      >
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
          <path d="M6 6l12 12M18 6L6 18" />
        </svg>
      </button>
    </div>

    <nav class="nav">
      <div v-for="group in navGroups" :key="group.id" class="nav-group">
        <div v-if="group.labelKey && !collapsed" class="nav-group-label">{{ t(group.labelKey) }}</div>
        <router-link
          v-for="item in group.items"
          :key="item.to"
          :to="item.to"
          class="nav-link"
          :class="{ active: isNavActive($route.path, item.to) }"
          :title="collapsed ? t(item.labelKey) : null"
          :aria-label="collapsed ? t(item.labelKey) : null"
          @click="$emit('navigate')"
        >
          <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path :d="item.icon" />
          </svg>
          <span v-if="!collapsed" class="nav-text">{{ t(item.labelKey) }}</span>
        </router-link>
      </div>
    </nav>

    <div class="sidebar-footer">
      <LanguageSwitcher />
      <button
        v-if="!isDrawer"
        type="button"
        class="icon-button collapse-button"
        :aria-label="t(collapsed ? 'nav.expandSidebar' : 'nav.collapseSidebar')"
        :title="t(collapsed ? 'nav.expandSidebar' : 'nav.collapseSidebar')"
        :aria-expanded="!collapsed"
        @click="$emit('toggle-collapse')"
      >
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path :d="collapsed ? 'M9 6l6 6-6 6' : 'M15 6l-6 6 6 6'" />
        </svg>
      </button>
    </div>
  </aside>
</template>

<script setup>
import { ref } from 'vue'
import LanguageSwitcher from './LanguageSwitcher.vue'
import { useI18n } from '../composables/useI18n'
import { navGroups, isNavActive } from '../navigation'

const props = defineProps({
  collapsed: { type: Boolean, default: false },
  isDrawer: { type: Boolean, default: false },
  open: { type: Boolean, default: false }
})

const emit = defineEmits(['close', 'navigate', 'toggle-collapse'])

const { t } = useI18n()
const root = ref(null)

// While the drawer is open, Tab and Shift+Tab wrap around inside it
const trapFocus = (event) => {
  if (event.key !== 'Tab' || !props.isDrawer || !props.open) return
  const focusable = root.value.querySelectorAll('a[href], button:not([disabled])')
  if (focusable.length === 0) return
  const first = focusable[0]
  const last = focusable[focusable.length - 1]
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first.focus()
  }
}

const focusFirst = () => {
  root.value?.querySelector('.nav-link')?.focus()
}

defineExpose({ focusFirst })
</script>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  width: var(--sidebar-width);
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--bg-sidebar);
  color: var(--text-on-dark);
  z-index: 200;
  transition: width 0.2s ease;
}

.sidebar.collapsed {
  width: var(--sidebar-width-collapsed);
}

/* Off-canvas drawer below 1024px. visibility keeps the closed drawer out of the tab order. */
.sidebar.drawer {
  position: fixed;
  left: 0;
  height: 100dvh;
  transform: translateX(-100%);
  visibility: hidden;
  transition: transform 0.2s ease, visibility 0s linear 0.2s;
}

.sidebar.drawer.open {
  transform: translateX(0);
  visibility: visible;
  transition: transform 0.2s ease;
}

.brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-4);
  border-bottom: 1px solid var(--bg-sidebar-hover);
}

.collapsed .brand {
  justify-content: center;
}

.brand-mark {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  flex-shrink: 0;
  border-radius: var(--radius-sm);
  background: var(--accent);
  color: #ffffff;
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
}

.brand-name {
  font-size: 0.875rem;
  font-weight: 600;
  color: #ffffff;
}

.brand-subtitle {
  font-size: 0.75rem;
  color: var(--text-on-dark-muted);
}

/* Only the link list scrolls, so the footer's language dropdown is never clipped */
.nav {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--space-3);
}

.nav-group + .nav-group {
  margin-top: var(--space-4);
}

.collapsed .nav-group + .nav-group {
  margin-top: var(--space-2);
  padding-top: var(--space-2);
  border-top: 1px solid var(--bg-sidebar-hover);
}

.nav-group-label {
  padding: 0 var(--space-3);
  margin-bottom: var(--space-1);
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-on-dark-muted);
}

.nav-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  min-height: 40px;
  border-radius: var(--radius-sm);
  color: var(--text-on-dark);
  text-decoration: none;
  font-size: 0.875rem;
  font-weight: 500;
}

.nav-link + .nav-link {
  margin-top: var(--space-1);
}

.collapsed .nav-link {
  justify-content: center;
}

.nav-link:hover {
  background: var(--bg-sidebar-hover);
}

.nav-link.active {
  background: var(--bg-sidebar-active);
  color: #ffffff;
}

/* 3px accent bar marking the current page */
.nav-link.active::before {
  content: '';
  position: absolute;
  left: 0;
  top: var(--space-2);
  bottom: var(--space-2);
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: #60a5fa;
}

.nav-link:focus-visible,
.icon-button:focus-visible {
  outline: 2px solid #60a5fa;
  outline-offset: 1px;
}

.nav-icon {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
}

.sidebar-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  padding: var(--space-3);
  border-top: 1px solid var(--bg-sidebar-hover);
}

.collapsed .sidebar-footer {
  flex-direction: column;
}

.icon-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  flex-shrink: 0;
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
  color: var(--text-on-dark);
  cursor: pointer;
}

.icon-button:hover {
  background: var(--bg-sidebar-hover);
}

/* The switcher sits at the bottom of the sidebar, so its menu must open upward and rightward */
.sidebar-footer :deep(.dropdown-menu) {
  top: auto;
  bottom: calc(100% + var(--space-2));
  left: 0;
  right: auto;
}

.sidebar-footer :deep(.language-button) {
  background: transparent;
  border-color: #334155;
  color: var(--text-on-dark);
}

.sidebar-footer :deep(.language-button:hover) {
  background: var(--bg-sidebar-hover);
}

.sidebar-footer :deep(.globe-icon),
.sidebar-footer :deep(.language-button .chevron) {
  color: var(--text-on-dark-muted);
}

/* Icon-only rail: show just the globe */
.collapsed .sidebar-footer :deep(.language-label),
.collapsed .sidebar-footer :deep(.language-button .chevron) {
  display: none;
}

.collapsed .sidebar-footer :deep(.language-button) {
  padding: var(--space-2);
}

@media (prefers-reduced-motion: reduce) {
  .sidebar,
  .sidebar.drawer {
    transition: none;
  }
}
</style>
