<template>
  <!-- On small screens, an expanded sidebar is an overlay: it gets a shadow but the page does not move -->
  <aside class="sidebar" :class="{ collapsed, 'mobile-open': isSmallScreen && !collapsed }">

    <!-- Brand zone -->
    <div class="brand">
      <div class="brand-text" v-show="!collapsed">
        <div class="brand-name">{{ t('nav.companyName') }}</div>
        <div class="brand-sub">{{ t('nav.subtitle') }}</div>
      </div>
      <button class="collapse-btn" @click="toggle" :title="collapsed ? 'Expand sidebar' : 'Collapse sidebar'" :aria-expanded="!collapsed" aria-label="Toggle sidebar">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
             stroke-linecap="round" stroke-linejoin="round" width="16" height="16">
          <polyline v-if="!collapsed" points="15 18 9 12 15 6" />
          <polyline v-else points="9 18 15 12 9 6" />
        </svg>
      </button>
    </div>

    <!-- Navigation zone -->
    <nav>
      <router-link
        v-for="item in navItems"
        :key="item.path"
        :to="item.path"
        class="nav-item"
        :class="{ active: isActive(item) }"
        :title="collapsed ? item.label : ''"
        @click="closeOnSmallScreen"
      >
        <svg class="nav-icon" viewBox="0 0 24 24" fill="none"
             stroke="currentColor" stroke-width="2"
             stroke-linecap="round" stroke-linejoin="round"
             aria-hidden="true"
             v-html="item.icon">
        </svg>
        <span class="nav-label">{{ item.label }}</span>
      </router-link>
    </nav>

    <!-- User zone -->
    <div class="user-zone">
      <div class="user-info" :title="collapsed ? currentUser.name : ''">
        <!-- getInitials needs the name string; calling it with no argument made name.split() fail on undefined and blanked the app -->
        <div class="avatar">{{ getInitials(currentUser.name) }}</div>
        <div class="user-text" v-show="!collapsed">
          <div class="user-name">{{ currentUser.name }}</div>
          <div class="user-email">{{ currentUser.email }}</div>
        </div>
      </div>
    </div>

  </aside>
</template>

<script>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuth } from '../composables/useAuth'
import { useI18n } from '../composables/useI18n'
import { useSidebar } from '../composables/useSidebar'

export default {
  name: 'AppSidebar',
  setup() {
    const route = useRoute()
    const { currentUser, getInitials } = useAuth()
    const { t } = useI18n()
    const { collapsed, toggle, isSmallScreen, closeOnSmallScreen } = useSidebar()

    const navItems = computed(() => [
      {
        path: '/',
        label: t('nav.overview'),
        icon: '<polyline points="3 9 12 2 21 9"/><path d="M9 22V12h6v10M3 9v13h18V9"/>'
      },
      {
        path: '/inventory',
        label: t('nav.inventory'),
        icon: '<path d="M20 7H4a2 2 0 00-2 2v10a2 2 0 002 2h16a2 2 0 002-2V9a2 2 0 00-2-2z"/><path d="M16 7V5a2 2 0 00-2-2h-4a2 2 0 00-2 2v2"/><line x1="12" y1="12" x2="12" y2="16"/><line x1="10" y1="14" x2="14" y2="14"/>'
      },
      {
        path: '/orders',
        label: t('nav.orders'),
        icon: '<path d="M6 2L3 6v14a2 2 0 002 2h14a2 2 0 002-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 01-8 0"/>'
      },
      {
        path: '/spending',
        label: t('nav.finance'),
        icon: '<line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 000 7h5a3.5 3.5 0 010 7H6"/>'
      },
      {
        path: '/demand',
        label: t('nav.demandForecast'),
        icon: '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>'
      },
      {
        path: '/reports',
        label: 'Reports',
        icon: '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>'
      },
      {
        path: '/restocking',
        label: 'Restocking',
        icon: '<path d="M21 16V8a2 2 0 00-1-1.73l-7-4a2 2 0 00-2 0l-7 4A2 2 0 003 8v8a2 2 0 001 1.73l7 4a2 2 0 002 0l7-4A2 2 0 0021 16z"/>'
      }
    ])

    const isActive = (item) => {
      if (item.path === '/') return route.path === '/'
      return route.path === item.path || route.path.startsWith(item.path + '/')
    }

    return { collapsed, toggle, isSmallScreen, closeOnSmallScreen, navItems, isActive, currentUser, getInitials, t }
  }
}
</script>

<style scoped>
.sidebar {
  position: fixed;
  left: 0; top: 0; bottom: 0;
  width: 240px;
  background: #0f172a;
  border-right: 1px solid #1e293b;
  display: flex;
  flex-direction: column;
  z-index: 100;
  transition: width 0.2s ease;
  overflow: hidden;
}

.sidebar.collapsed { width: 56px; }

/* Open as an overlay on small screens: lift it above the page with a shadow */
.sidebar.mobile-open { box-shadow: var(--shadow-lg); }

/* Brand */
.brand {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 12px;
  height: 56px;
  border-bottom: 1px solid #1e293b;
  flex-shrink: 0;
}

.sidebar.collapsed .brand { justify-content: center; }

.brand-text { overflow: hidden; white-space: nowrap; flex: 1; min-width: 0; }
.brand-name { font-size: 14px; font-weight: 700; color: #f8fafc; letter-spacing: -0.01em; }
.brand-sub  { font-size: 10.5px; color: #64748b; margin-top: 1px; }

.collapse-btn {
  background: none;
  border: none;
  cursor: pointer;
  color: #475569;
  padding: 6px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: color 0.15s, background 0.15s;
}
.collapse-btn:hover { color: #f8fafc; background: #1e293b; }

/* Nav */
nav {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 8px 0;
  scrollbar-width: none;
}
nav::-webkit-scrollbar { display: none; }

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  margin: 1px 8px;
  border-radius: 7px;
  color: #94a3b8;
  text-decoration: none;
  font-size: 13.5px;
  font-weight: 500;
  white-space: nowrap;
  transition: background 0.15s, color 0.15s;
  position: relative;
  min-width: 0;
}

.nav-item:hover { background: #1e293b; color: #f8fafc; }

.nav-item.active {
  background: #1e40af;
  color: #f8fafc;
}

.nav-item.active::before {
  content: '';
  position: absolute;
  left: -8px;
  top: 25%; bottom: 25%;
  width: 3px;
  background: #3b82f6;
  border-radius: 0 2px 2px 0;
}

.sidebar.collapsed .nav-item {
  justify-content: center;
  padding: 10px;
  margin: 1px 6px;
}

.sidebar.collapsed .nav-item::before { display: none; }

.nav-icon {
  width: 17px;
  height: 17px;
  flex-shrink: 0;
}

.nav-label {
  overflow: hidden;
  transition: opacity 0.15s;
  white-space: nowrap;
}
.sidebar.collapsed .nav-label { opacity: 0; width: 0; pointer-events: none; }

/* User zone */
.user-zone {
  border-top: 1px solid #1e293b;
  padding: 8px;
  flex-shrink: 0;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px;
  border-radius: 7px;
  cursor: default;
  transition: background 0.15s;
  min-width: 0;
}
.user-info:hover { background: #1e293b; }

.sidebar.collapsed .user-info { justify-content: center; }

.avatar {
  width: 30px; height: 30px;
  border-radius: 50%;
  background: #2563eb;
  color: #fff;
  display: flex; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 700;
  flex-shrink: 0;
  letter-spacing: 0.02em;
}

.user-text { min-width: 0; overflow: hidden; }
.user-name  { font-size: 12.5px; font-weight: 600; color: #f8fafc; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.user-email { font-size: 11px; color: #64748b; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-top: 1px; }

/* On small screens the sidebar is always in icons-only mode */
@media (max-width: 1023px) {
  .sidebar { width: 56px; }
  .brand { justify-content: center; padding: 0 8px; }
  .nav-item { justify-content: center; padding: 10px; margin: 1px 6px; }
  .nav-item::before { display: none; }
  .nav-label { opacity: 0; width: 0; pointer-events: none; }
  .user-info { justify-content: center; }
}
</style>
