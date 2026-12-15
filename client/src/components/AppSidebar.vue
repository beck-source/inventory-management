<template>
  <aside
    id="app-sidebar"
    class="sidebar"
    :class="{ open: drawerOpen, rail: collapsed }"
    :aria-label="t('nav.companyName')"
  >
    <div class="brand">
      <span class="brand-mark" aria-hidden="true">
        <Icon name="inventory" :size="20" />
      </span>
      <div v-if="!collapsed" class="brand-text">
        <span class="brand-name">{{ t('nav.companyName') }}</span>
        <span class="brand-sub">{{ t('nav.subtitle') }}</span>
      </div>
      <!-- Only visible inside the mobile drawer -->
      <button
        v-if="!collapsed"
        class="icon-btn drawer-close"
        type="button"
        aria-label="Close navigation"
        @click="$emit('close-drawer')"
      >
        <Icon name="close" />
      </button>
    </div>

    <nav class="nav">
      <ul>
        <li v-for="item in items" :key="item.to">
          <router-link
            :to="item.to"
            class="nav-item"
            exact-active-class="active"
            :title="collapsed ? item.label : null"
            :aria-label="collapsed ? item.label : null"
            @click="$emit('close-drawer')"
          >
            <Icon :name="item.icon" />
            <span v-if="!collapsed" class="nav-label">{{ item.label }}</span>
          </router-link>
        </li>
      </ul>
    </nav>

    <div class="sidebar-footer">
      <LanguageSwitcher :collapsed="collapsed" />
      <ProfileMenu
        :collapsed="collapsed"
        @show-profile-details="$emit('show-profile-details')"
        @show-tasks="$emit('show-tasks')"
      />
      <div class="footer-actions">
        <button
          class="icon-btn"
          type="button"
          :aria-label="theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'"
          :title="theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'"
          @click="toggleTheme"
        >
          <Icon :name="theme === 'dark' ? 'sun' : 'moon'" />
        </button>
        <button
          class="icon-btn collapse-btn"
          type="button"
          :aria-label="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
          :title="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
          :aria-pressed="collapsed"
          @click="$emit('toggle-collapse')"
        >
          <Icon :name="collapsed ? 'chevronRight' : 'chevronLeft'" />
        </button>
      </div>
    </div>
  </aside>
</template>

<script>
import { computed } from 'vue'
import Icon from './Icon.vue'
import LanguageSwitcher from './LanguageSwitcher.vue'
import ProfileMenu from './ProfileMenu.vue'
import { useI18n } from '../composables/useI18n'
import { useTheme } from '../composables/useTheme'

export default {
  name: 'AppSidebar',
  components: { Icon, LanguageSwitcher, ProfileMenu },
  props: {
    // Effective collapsed state: App.vue passes false on mobile so the drawer shows labels
    collapsed: { type: Boolean, default: false },
    drawerOpen: { type: Boolean, default: false }
  },
  emits: ['toggle-collapse', 'close-drawer', 'show-profile-details', 'show-tasks'],
  setup() {
    const { t } = useI18n()
    const { theme, toggleTheme } = useTheme()

    // Same routes and i18n keys as the old top nav; "Reports" never had a key.
    const items = computed(() => [
      { to: '/', icon: 'dashboard', label: t('nav.overview') },
      { to: '/inventory', icon: 'inventory', label: t('nav.inventory') },
      { to: '/orders', icon: 'orders', label: t('nav.orders') },
      { to: '/spending', icon: 'finance', label: t('nav.finance') },
      { to: '/demand', icon: 'forecast', label: t('nav.demandForecast') },
      { to: '/reports', icon: 'reports', label: 'Reports' }
    ])

    return { t, items, theme, toggleTheme }
  }
}
</script>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--sidebar-bg);
  border-right: 1px solid var(--sidebar-border);
  padding: var(--space-4) var(--space-3);
  /* Visible so footer popovers (profile, language) can extend past the 64px rail;
     the nav list scrolls on its own instead. */
  overflow: visible;
  z-index: 50;
}

.brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 0 var(--space-2) var(--space-4);
  min-height: 56px;
}

.sidebar.rail .brand {
  justify-content: center;
  padding: 0 0 var(--space-4);
}

.brand-mark {
  width: 36px;
  height: 36px;
  border-radius: var(--radius-md);
  background: var(--color-accent);
  color: var(--color-on-solid);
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
  font-size: var(--text-base);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
  line-height: 1.2;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.brand-sub {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.nav {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}

.nav ul {
  list-style: none;
  display: grid;
  gap: var(--space-1);
}

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-text-muted);
  text-decoration: none;
  font-size: var(--text-sm);
  font-weight: 500;
  transition: background var(--transition), color var(--transition);
}

.sidebar.rail .nav-item {
  justify-content: center;
  padding: 0;
}

.nav-item:hover {
  background: var(--sidebar-item-hover);
  color: var(--color-text);
}

.nav-item.active,
.nav-item[aria-current='page'] {
  background: var(--sidebar-item-active-bg);
  color: var(--sidebar-item-active-fg);
}

.nav-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sidebar-footer {
  display: grid;
  gap: var(--space-2);
  padding-top: var(--space-4);
  border-top: 1px solid var(--sidebar-border);
}

.footer-actions {
  display: flex;
  gap: var(--space-1);
  justify-content: space-between;
}

.sidebar.rail .footer-actions {
  flex-direction: column;
  align-items: center;
}

.drawer-close {
  display: none;
}

@media (max-width: 767px) {
  /* Off-canvas drawer: always full-width with labels (collapsed state is ignored) */
  .sidebar {
    position: fixed;
    inset: 0 auto 0 0;
    width: var(--sidebar-w);
    transform: translateX(-100%);
    /* Delay hiding until the slide-out finishes; hidden drawer must not be tabbable */
    transition: transform var(--transition), visibility 0s linear var(--transition);
    visibility: hidden;
  }

  .sidebar.open {
    transform: translateX(0);
    box-shadow: var(--shadow-lg);
    visibility: visible;
    transition: transform var(--transition), visibility 0s;
  }

  .drawer-close {
    display: inline-flex;
  }

  .collapse-btn {
    display: none;
  }
}
</style>
