<template>
  <aside id="app-sidebar" class="sidebar" :class="{ 'is-open': open }">
    <div class="sidebar-brand">
      <div class="brand-mark" aria-hidden="true">{{ brandInitial }}</div>
      <div class="brand-text">
        <h1>{{ t('nav.companyName') }}</h1>
        <span class="subtitle">{{ t('nav.subtitle') }}</span>
      </div>
    </div>

    <nav class="sidebar-nav" :aria-label="t('nav.primaryNavigation')">
      <router-link
        v-for="item in items"
        :key="item.to"
        :to="item.to"
        class="sidebar-link"
        :class="{ active: $route.path === item.to }"
        :title="t(item.label)"
      >
        <svg
          class="sidebar-icon"
          viewBox="0 0 24 24"
          width="20"
          height="20"
          fill="none"
          stroke="currentColor"
          stroke-width="1.75"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path v-for="d in item.paths" :key="d" :d="d" />
        </svg>
        <span class="sidebar-label">{{ t(item.label) }}</span>
      </router-link>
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
import { useI18n } from '../composables/useI18n'
import ProfileMenu from './ProfileMenu.vue'
import LanguageSwitcher from './LanguageSwitcher.vue'

defineProps({
  open: { type: Boolean, default: false }
})
defineEmits(['show-profile-details', 'show-tasks'])

const { t } = useI18n()

const brandInitial = computed(() => (t('nav.companyName') || '').charAt(0))

const items = [
  { to: '/', label: 'nav.overview', paths: ['M3 3h7v9H3z', 'M14 3h7v5h-7z', 'M14 12h7v9h-7z', 'M3 16h7v5H3z'] },
  { to: '/inventory', label: 'nav.inventory', paths: ['M21 8l-9-5-9 5 9 5 9-5z', 'M3 8v8l9 5 9-5V8', 'M12 13v8'] },
  { to: '/orders', label: 'nav.orders', paths: ['M6 3h12v18l-3-2-3 2-3-2-3 2z', 'M9 8h6', 'M9 12h6'] },
  { to: '/spending', label: 'nav.finance', paths: ['M3 7a2 2 0 012-2h13v4', 'M3 7v10a2 2 0 002 2h15V9H5a2 2 0 01-2-2z', 'M16 14h2'] },
  { to: '/demand', label: 'nav.demandForecast', paths: ['M3 17l6-6 4 4 8-8', 'M15 7h6v6'] },
  { to: '/restocking', label: 'nav.restocking', paths: ['M20 11a8 8 0 00-14.9-3', 'M4 4v4h4', 'M4 13a8 8 0 0014.9 3', 'M20 20v-4h-4'] },
  { to: '/reports', label: 'nav.reports', paths: ['M3 20h18', 'M6 20v-8', 'M12 20V5', 'M18 20V9'] }
]
</script>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  height: 100dvh;
  z-index: 200;
  display: flex;
  flex-direction: column;
  background: var(--sidebar-bg);
  border-right: 1px solid var(--sidebar-border);
  color: var(--sidebar-text);
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: var(--topbar-height);
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--sidebar-border);
  flex-shrink: 0;
}

.brand-mark {
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-md);
  background: var(--color-accent);
  color: #ffffff;
  font-size: var(--text-md);
  font-weight: 600;
}

.brand-text {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.brand-text h1 {
  font-size: var(--text-base);
  font-weight: 600;
  color: var(--sidebar-text-active);
  line-height: 1.3;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.subtitle {
  font-size: var(--text-xs);
  color: var(--sidebar-text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Only the link list scrolls, so footer dropdowns are never clipped */
.sidebar-nav {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-4) var(--space-3);
}

.sidebar-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--sidebar-text);
  text-decoration: none;
  font-size: var(--text-base);
  font-weight: 500;
  transition: background-color var(--transition), color var(--transition);
}

.sidebar-link:hover {
  background: var(--sidebar-hover);
  color: var(--sidebar-text-active);
}

.sidebar-link.active {
  background: var(--sidebar-active);
  color: var(--sidebar-text-active);
}

.sidebar-link.active::before {
  content: '';
  position: absolute;
  left: calc(-1 * var(--space-3));
  top: var(--space-2);
  bottom: var(--space-2);
  width: 3px;
  border-radius: 0 2px 2px 0;
  background: var(--sidebar-accent);
}

.sidebar-link:focus-visible,
.sidebar-footer :deep(button:focus-visible) {
  outline-color: var(--sidebar-accent);
}

.sidebar-icon {
  flex-shrink: 0;
}

.sidebar-label {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Footer is outside the scroller; dropdowns open upward */
.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3);
  border-top: 1px solid var(--sidebar-border);
  flex-shrink: 0;
}

.sidebar-footer :deep(.language-button),
.sidebar-footer :deep(.profile-button) {
  width: 100%;
  background: transparent;
  border-color: var(--sidebar-border);
  color: var(--sidebar-text);
}

.sidebar-footer :deep(.language-button:hover),
.sidebar-footer :deep(.profile-button:hover) {
  background: var(--sidebar-hover);
  border-color: var(--sidebar-text-muted);
}

.sidebar-footer :deep(.profile-name) {
  color: var(--sidebar-text-active);
  flex: 1;
  text-align: left;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sidebar-footer :deep(.language-label) {
  flex: 1;
  text-align: left;
}

.sidebar-footer :deep(.globe-icon),
.sidebar-footer :deep(.chevron) {
  color: var(--sidebar-text-muted);
}

/* Icon-only */
@media (max-width: 1024px) {
  .sidebar-brand {
    justify-content: center;
    padding: 0;
  }

  .brand-text,
  .sidebar-label {
    display: none;
  }

  .sidebar-link {
    justify-content: center;
    padding: 0;
  }

  .sidebar-footer :deep(.language-label),
  .sidebar-footer :deep(.profile-name),
  .sidebar-footer :deep(.chevron) {
    display: none;
  }

  .sidebar-footer :deep(.language-button),
  .sidebar-footer :deep(.profile-button) {
    justify-content: center;
    padding-left: 0;
    padding-right: 0;
  }
}

/* Overlay drawer */
@media (max-width: 768px) {
  .sidebar {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    width: var(--sidebar-width);
    z-index: 300;
    transform: translateX(-100%);
    visibility: hidden;
    transition: transform var(--transition), visibility var(--transition);
  }

  .sidebar.is-open {
    transform: translateX(0);
    visibility: visible;
    box-shadow: var(--shadow-md);
  }

  .sidebar-brand {
    justify-content: flex-start;
    padding: 0 var(--space-4);
  }

  .brand-text {
    display: flex;
  }

  .sidebar-label {
    display: inline;
  }

  .sidebar-link {
    justify-content: flex-start;
    padding: 0 var(--space-3);
  }

  .sidebar-footer :deep(.language-label),
  .sidebar-footer :deep(.profile-name),
  .sidebar-footer :deep(.chevron) {
    display: inline;
  }

  .sidebar-footer :deep(.language-button),
  .sidebar-footer :deep(.profile-button) {
    justify-content: flex-start;
    padding-left: var(--space-3);
    padding-right: var(--space-3);
  }
}
</style>
