<template>
  <aside class="sidebar" :class="{ collapsed: isCollapsed, 'mobile-nav': isMobileNav }">
    <!-- Logo/Branding area -->
    <div class="sidebar-header">
      <div class="logo-container">
        <div class="logo">📦</div>
        <div v-if="!isCollapsed && !isMobileNav" class="branding">
          <h1>Catalyst</h1>
          <p>Inventory</p>
        </div>
      </div>
      <button class="collapse-btn" @click="toggleCollapse" :title="isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'">
        <span>≡</span>
      </button>
    </div>

    <!-- Navigation Menu -->
    <nav class="sidebar-nav">
      <div v-for="section in navSections" :key="section.name" class="nav-section">
        <div v-if="!isCollapsed && !isMobileNav" class="nav-section-title">{{ section.name }}</div>
        <div class="nav-items">
          <router-link
            v-for="item in section.items"
            :key="item.path"
            :to="item.path"
            :class="{ active: $route.path === item.path }"
            class="nav-item"
            :title="item.label"
          >
            <span class="nav-icon">{{ item.icon }}</span>
            <span v-if="!isCollapsed && !isMobileNav" class="nav-label">{{ item.label }}</span>
          </router-link>
        </div>
      </div>
    </nav>

    <!-- Bottom Tools (Language, Profile) -->
    <div class="sidebar-footer">
      <LanguageSwitcher v-if="!isCollapsed && !isMobileNav" />
      <ProfileMenu />
    </div>
  </aside>

  <!-- Mobile Menu Overlay -->
  <Teleport to="body" v-if="isMobileNav && isCollapsed">
    <div class="mobile-overlay" @click="isCollapsed = true"></div>
  </Teleport>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useI18n } from '../composables/useI18n'
import LanguageSwitcher from './LanguageSwitcher.vue'
import ProfileMenu from './ProfileMenu.vue'

const isCollapsed = ref(false)
const isMobileNav = ref(false)
const { t } = useI18n()

const navSections = [
  {
    name: 'Dashboard',
    items: [
      { path: '/', label: 'Overview', icon: '📊' },
    ]
  },
  {
    name: 'Operations',
    items: [
      { path: '/inventory', label: 'Inventory', icon: '📦' },
      { path: '/demand', label: 'Demand Forecast', icon: '📈' },
      { path: '/restocking', label: 'Restocking', icon: '🔄' }
    ]
  },
  {
    name: 'Orders & Finance',
    items: [
      { path: '/orders', label: 'Orders', icon: '🛒' },
      { path: '/spending', label: 'Finance', icon: '💰' }
    ]
  },
  {
    name: 'Reports',
    items: [
      { path: '/reports', label: 'Reports', icon: '📋' }
    ]
  }
]

const toggleCollapse = () => {
  isCollapsed.value = !isCollapsed.value
}

const handleResize = () => {
  const isNowMobile = window.innerWidth < 768
  isMobileNav.value = isNowMobile
  
  if (isNowMobile) {
    isCollapsed.value = true
  }
}

onMounted(() => {
  handleResize()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
})
</script>

<style scoped>
.sidebar {
  width: 280px;
  background: #ffffff;
  border-right: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  height: 100vh;
  position: fixed;
  left: 0;
  top: 0;
  transition: width 0.3s ease;
  overflow-y: auto;
  z-index: 100;
}

.sidebar.collapsed {
  width: 80px;
}

.sidebar.mobile-nav {
  width: 80px;
}

.sidebar.mobile-nav.collapsed {
  width: 80px;
  box-shadow: none;
  transform: translateX(0);
}

.sidebar-header {
  padding: 1.5rem 1rem;
  border-bottom: 1px solid #e2e8f0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  flex-shrink: 0;
}

.logo-container {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex: 1;
  min-width: 0;
}

.logo {
  font-size: 1.75rem;
  flex-shrink: 0;
}

.branding {
  min-width: 0;
}

.branding h1 {
  font-size: 1.125rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
  white-space: nowrap;
}

.branding p {
  font-size: 0.75rem;
  color: #64748b;
  margin: 0;
  white-space: nowrap;
}

.collapse-btn {
  background: none;
  border: none;
  font-size: 1.25rem;
  color: #64748b;
  cursor: pointer;
  padding: 0.25rem;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: color 0.2s;
  border-radius: 6px;
}

.collapse-btn:hover {
  color: #0f172a;
  background: #f1f5f9;
}

.sidebar-nav {
  flex: 1;
  padding: 1rem 0;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  overflow-y: auto;
}

.nav-section {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.nav-section-title {
  padding: 0.5rem 1rem;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  color: #94a3b8;
  letter-spacing: 0.05em;
}

.nav-items {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.nav-item {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  color: #64748b;
  text-decoration: none;
  font-size: 0.938rem;
  font-weight: 500;
  transition: all 0.15s ease;
  border-left: 3px solid transparent;
  cursor: pointer;
  position: relative;
}

.nav-item:hover {
  background: #f8fafc;
  color: #0f172a;
}

.nav-item.active {
  background: #eff6ff;
  color: #2563eb;
  border-left-color: #2563eb;
  font-weight: 600;
}

.nav-icon {
  font-size: 1.125rem;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.nav-label {
  flex: 1;
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar.collapsed .nav-label {
  display: none;
}

.sidebar.collapsed .nav-section-title {
  display: none;
}

.sidebar-footer {
  padding: 1rem;
  border-top: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  flex-shrink: 0;
}

/* Scrollbar styling */
.sidebar::-webkit-scrollbar {
  width: 6px;
}

.sidebar::-webkit-scrollbar-track {
  background: transparent;
}

.sidebar::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 3px;
}

.sidebar::-webkit-scrollbar-thumb:hover {
  background: #94a3b8;
}

/* Mobile overlay for sidebar */
.mobile-overlay {
  position: fixed;
  top: 0;
  left: 80px;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  z-index: 99;
  display: none;
}

/* Responsive Design */
@media (max-width: 1024px) {
  .sidebar {
    width: 280px;
  }

  .sidebar.collapsed {
    width: 80px;
  }

  .sidebar-header {
    padding: 1.25rem 0.75rem;
  }
}

@media (max-width: 768px) {
  .sidebar {
    width: 80px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  }

  .sidebar.collapsed {
    width: 80px;
  }

  .sidebar-header {
    padding: 1rem 0.75rem;
  }

  .logo-container {
    justify-content: center;
    flex: 0;
  }

  .collapse-btn {
    display: none;
  }

  .sidebar-nav {
    padding: 0.75rem 0;
    gap: 0.75rem;
  }

  .nav-section {
    gap: 0.25rem;
  }

  .nav-item {
    justify-content: center;
    padding: 0.75rem;
    border-left: none;
    border-bottom: 3px solid transparent;
  }

  .nav-item:hover {
    background: #f8fafc;
  }

  .nav-item.active {
    background: #eff6ff;
    border-left: none;
    border-bottom-color: #2563eb;
    color: #2563eb;
  }

  .nav-label {
    display: none;
  }

  .nav-section-title {
    display: none;
  }

  .sidebar-footer {
    padding: 0.75rem;
    gap: 0.5rem;
  }

  .mobile-overlay {
    display: block;
  }
}

@media (max-width: 480px) {
  .sidebar {
    width: 70px;
  }

  .sidebar-header {
    padding: 0.75rem 0.5rem;
  }

  .logo {
    font-size: 1.5rem;
  }

  .nav-item {
    padding: 0.65rem;
  }

  .nav-icon {
    font-size: 1rem;
  }

  .sidebar-footer {
    padding: 0.5rem;
  }
}
</style>
