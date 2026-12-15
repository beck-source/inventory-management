<template>
  <div class="app" :class="{ 'is-collapsed': collapsed }">
    <div
      v-if="drawerOpen"
      class="sidebar-backdrop"
      aria-hidden="true"
      @click="closeDrawer"
    ></div>

    <aside id="app-sidebar" class="sidebar" :class="{ 'is-open': drawerOpen }">
      <div class="sidebar-brand">
        <span class="brand-mark" aria-hidden="true">{{ brandInitial }}</span>
        <div class="brand-text">
          <h1 class="brand-name">{{ t('nav.companyName') }}</h1>
          <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
        </div>
        <button
          type="button"
          class="sidebar-close"
          :aria-label="t('nav.closeMenu')"
          @click="closeDrawer"
        >
          <NavIcon name="close" />
        </button>
      </div>

      <nav class="sidebar-nav" :aria-label="t('nav.primary')">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-link"
          :title="collapsed ? item.label : null"
        >
          <NavIcon :name="item.icon" />
          <span class="nav-label">{{ item.label }}</span>
        </router-link>
      </nav>

      <button
        type="button"
        class="collapse-toggle"
        :aria-expanded="collapsed ? 'false' : 'true'"
        :aria-label="collapseLabel"
        :title="collapseLabel"
        @click="toggleCollapsed"
      >
        <NavIcon name="chevron-left" class="collapse-chevron" />
        <span class="nav-label">{{ collapseLabel }}</span>
      </button>
    </aside>

    <div class="content-column">
      <header class="topbar">
        <button
          type="button"
          class="menu-button"
          :aria-label="t('nav.menu')"
          aria-controls="app-sidebar"
          :aria-expanded="drawerOpen ? 'true' : 'false'"
          @click="drawerOpen = true"
        >
          <NavIcon name="menu" />
        </button>
        <FilterBar />
        <div class="topbar-actions">
          <LanguageSwitcher />
          <ProfileMenu
            @show-profile-details="showProfileDetails = true"
            @show-tasks="showTasks = true"
          />
        </div>
      </header>
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'
import NavIcon from './components/NavIcon.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher,
    NavIcon
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const route = useRoute()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])
    const drawerOpen = ref(false)

    const navItems = computed(() => [
      { to: '/', icon: 'overview', label: t('nav.overview') },
      { to: '/inventory', icon: 'inventory', label: t('nav.inventory') },
      { to: '/orders', icon: 'orders', label: t('nav.orders') },
      { to: '/restocking', icon: 'restocking', label: t('nav.restocking') },
      { to: '/spending', icon: 'finance', label: t('nav.finance') },
      { to: '/demand', icon: 'demand', label: t('nav.demandForecast') },
      { to: '/reports', icon: 'reports', label: 'Reports' }
    ])

    const closeDrawer = () => {
      drawerOpen.value = false
    }

    /*
     * Sidebar state precedence (desktop widths, i.e. above the 720px drawer breakpoint):
     *   1. a manual choice saved in localStorage ('sidebarCollapsed') always wins;
     *   2. otherwise auto: collapsed rail at <=1100px, expanded above.
     * At <=720px the sidebar is an off-canvas drawer and is never rendered as a rail.
     * Keep the 1100px / 720px values in sync with the CSS media queries below.
     */
    const STORAGE_KEY = 'sidebarCollapsed'
    const readStored = () => {
      try {
        const v = window.localStorage.getItem(STORAGE_KEY)
        return v === 'true' ? true : v === 'false' ? false : null
      } catch (err) {
        return null
      }
    }
    const userCollapsed = ref(readStored())
    const narrow = ref(false)
    const mobile = ref(false)
    const collapsed = computed(() => {
      if (mobile.value) return false
      return userCollapsed.value !== null ? userCollapsed.value : narrow.value
    })
    const collapseLabel = computed(() =>
      collapsed.value ? t('nav.expandSidebar') : t('nav.collapseSidebar')
    )
    const brandInitial = computed(() => (t('nav.companyName') || '').trim().charAt(0).toUpperCase())

    const toggleCollapsed = () => {
      userCollapsed.value = !collapsed.value
      try {
        window.localStorage.setItem(STORAGE_KEY, String(userCollapsed.value))
      } catch (err) {
        // storage unavailable (private mode); keep the in-memory choice
      }
    }

    let narrowQuery = null
    let mobileQuery = null
    const onNarrow = (e) => { narrow.value = e.matches }
    const onMobile = (e) => {
      mobile.value = e.matches
      if (!e.matches) closeDrawer()
    }

    const onKeydown = (event) => {
      if (event.key === 'Escape' && drawerOpen.value) closeDrawer()
    }

    // Close the mobile drawer after navigating
    watch(() => route.fullPath, closeDrawer)

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(() => {
      loadTasks()
      window.addEventListener('keydown', onKeydown)
      narrowQuery = window.matchMedia('(max-width: 1100px)')
      mobileQuery = window.matchMedia('(max-width: 720px)')
      narrow.value = narrowQuery.matches
      mobile.value = mobileQuery.matches
      narrowQuery.addEventListener('change', onNarrow)
      mobileQuery.addEventListener('change', onMobile)
    })

    onBeforeUnmount(() => {
      window.removeEventListener('keydown', onKeydown)
      if (narrowQuery) narrowQuery.removeEventListener('change', onNarrow)
      if (mobileQuery) mobileQuery.removeEventListener('change', onMobile)
    })

    return {
      t,
      collapsed,
      collapseLabel,
      brandInitial,
      toggleCollapsed,
      navItems,
      drawerOpen,
      closeDrawer,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
:root {
  /* Spacing: 4px base */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-5: 1.25rem;
  --space-6: 1.5rem;
  --space-8: 2rem;
  --space-10: 2.5rem;

  /* Type scale */
  --text-xs: 0.75rem;
  --text-sm: 0.875rem;
  --text-base: 0.9375rem;
  --text-lg: 1.125rem;
  --text-xl: 1.375rem;
  --text-2xl: 1.75rem;
  --text-3xl: 2.25rem;
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;

  /* Neutrals (slate) */
  --bg-app: #f8fafc;
  --bg-surface: #ffffff;
  --bg-subtle: #f1f5f9;
  --bg-sidebar: #0f172a;
  --border: #e2e8f0;
  --border-strong: #cbd5e1;
  --text: #0f172a;
  --text-body: #334155;
  --text-muted: #64748b;
  --text-subtle: #94a3b8;

  /* Brand + semantic */
  --accent: #2563eb;
  --accent-soft: #eff6ff;
  --success: #16a34a;
  --warning: #d97706;
  --danger: #dc2626;
  --info: #2563eb;
  --success-soft: #d1fae5;
  --success-text: #065f46;
  --warning-soft: #fef3c7;
  --warning-text: #92400e;
  --danger-soft: #fee2e2;
  --danger-text: #991b1b;
  --info-soft: #dbeafe;
  --info-text: #1e40af;
  --neutral-soft: #e0e7ff;
  --neutral-text: #3730a3;

  /* Sidebar palette */
  --sidebar-text: #cbd5e1;
  --sidebar-text-strong: #ffffff;
  --sidebar-hover: rgba(255, 255, 255, 0.06);
  --sidebar-active: rgba(59, 130, 246, 0.18);
  --sidebar-border: rgba(255, 255, 255, 0.08);

  /* Shape and depth */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);
  --shadow-lg: 0 10px 25px rgba(15, 23, 42, 0.12);
  --focus-ring: 0 0 0 3px rgba(37, 99, 235, 0.35);

  /* Layout */
  --sidebar-width: 15rem;
  --sidebar-width-collapsed: 4rem;
  --content-max: 90rem;
  --transition: 150ms ease;

  /*
   * Layering: content < topbar (30) < sidebar backdrop (900) < drawer (910)
   * < dropdowns inside topbar (1000, scoped in their components)
   * < modals (1000 / 2000, scoped). Modals must stay above the sidebar.
   */
  --z-topbar: 30;
  --z-backdrop: 900;
  --z-drawer: 910;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: var(--font-sans);
  background: var(--bg-app);
  color: var(--text-body);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* Shell: fixed sidebar column + content column.
   minmax(0, 1fr) lets the content column shrink below its min-content width,
   so wide tables scroll inside .table-container instead of stretching the page. */
.app {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
  transition: grid-template-columns 180ms ease;
}

.app.is-collapsed {
  grid-template-columns: var(--sidebar-width-collapsed) minmax(0, 1fr);
}

/* Visually hidden but still read by screen readers (rail mode labels). */
.app.is-collapsed .nav-label,
.app.is-collapsed .brand-text,
.app.is-collapsed .collapse-toggle .nav-label {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

.brand-mark {
  display: none;
  align-items: center;
  justify-content: center;
  width: 2.25rem;
  height: 2.25rem;
  border-radius: var(--radius-md);
  background: var(--accent);
  color: var(--sidebar-text-strong);
  font-weight: 700;
  font-size: var(--text-base);
}

.app.is-collapsed .brand-mark {
  display: inline-flex;
}

.app.is-collapsed .sidebar-brand {
  justify-content: center;
  padding-left: var(--space-2);
  padding-right: var(--space-2);
}

.app.is-collapsed .nav-link,
.app.is-collapsed .collapse-toggle {
  justify-content: center;
  padding-left: 0;
  padding-right: 0;
}

.app.is-collapsed .sidebar-nav {
  padding-left: var(--space-2);
  padding-right: var(--space-2);
}

.app.is-collapsed .collapse-chevron {
  transform: rotate(180deg);
}

.collapse-toggle {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  margin: auto var(--space-3) var(--space-4);
  min-height: 2.5rem;
  padding: var(--space-2) var(--space-3);
  background: transparent;
  border: 1px solid var(--sidebar-border);
  border-radius: var(--radius-md);
  color: var(--sidebar-text);
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: 500;
  cursor: pointer;
  transition: background-color var(--transition), color var(--transition);
}

.app.is-collapsed .collapse-toggle {
  margin-left: var(--space-2);
  margin-right: var(--space-2);
}

.collapse-toggle:hover {
  background: var(--sidebar-hover);
  color: var(--sidebar-text-strong);
}

.collapse-toggle:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.collapse-chevron {
  transition: transform 180ms ease;
}

.sidebar {
  position: sticky;
  top: 0;
  align-self: start;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--bg-sidebar);
  color: var(--sidebar-text);
  overflow-y: auto;
}

.sidebar-brand {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-2);
  padding: var(--space-6) var(--space-5) var(--space-5);
  border-bottom: 1px solid var(--sidebar-border);
}

.brand-name {
  font-size: var(--text-lg);
  font-weight: 700;
  color: var(--sidebar-text-strong);
  letter-spacing: -0.025em;
  line-height: 1.25;
}

.brand-subtitle {
  display: block;
  margin-top: var(--space-1);
  font-size: var(--text-xs);
  color: var(--text-subtle);
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-4) var(--space-3);
}

.nav-link {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: 2.5rem;
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  color: var(--sidebar-text);
  text-decoration: none;
  font-size: var(--text-base);
  font-weight: 500;
  transition: background-color var(--transition), color var(--transition);
}

.nav-link:hover {
  background: var(--sidebar-hover);
  color: var(--sidebar-text-strong);
}

.nav-link:focus-visible,
.menu-button:focus-visible,
.sidebar-close:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* '/' is a prefix of every route, so it only counts as active on an exact match
   (router-link-active would match everywhere); other routes use the router classes. */
.nav-link[aria-current='page'] {
  background: var(--sidebar-active);
  color: var(--sidebar-text-strong);
}

.nav-link.router-link-active:not([href='/']) {
  background: var(--sidebar-active);
  color: var(--sidebar-text-strong);
}

.nav-link[href='/']:not([aria-current='page']) {
  background: transparent;
}

.nav-link[href='/']:not([aria-current='page']):hover {
  background: var(--sidebar-hover);
}

.nav-link[aria-current='page'] .nav-icon,
.nav-link.router-link-active:not([href='/']) .nav-icon {
  color: #60a5fa;
}

.nav-label {
  min-width: 0;
  overflow-wrap: anywhere;
}

.sidebar-close,
.menu-button {
  display: none;
  align-items: center;
  justify-content: center;
  width: 2.5rem;
  height: 2.5rem;
  flex-shrink: 0;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background-color var(--transition);
}

.sidebar-close {
  background: transparent;
  border: none;
  color: var(--sidebar-text);
}

.sidebar-close:hover {
  background: var(--sidebar-hover);
}

.menu-button {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  color: var(--text-body);
}

.menu-button:hover {
  background: var(--bg-app);
  border-color: var(--border-strong);
}

.content-column {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

/* Overflow must stay visible here: the language/profile dropdowns are absolutely
   positioned below this strip and would be clipped otherwise. */
.topbar {
  position: sticky;
  top: 0;
  z-index: var(--z-topbar);
  display: flex;
  align-items: center;
  gap: var(--space-4);
  padding: var(--space-3) var(--space-8);
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border);
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  margin-left: auto;
  flex-shrink: 0;
}

.sidebar-backdrop {
  display: none;
}

.main-content {
  flex: 1;
  width: 100%;
  max-width: var(--content-max);
  margin: 0 auto;
  padding: var(--space-6) var(--space-8) var(--space-10);
}

/* 720px: below this the sidebar becomes an off-canvas drawer. Must match
   mobileQuery in the script (the rail is never applied in drawer mode).
   The 1100px auto-collapse is handled in JS (see sidebar state precedence). */
@media (max-width: 720px) {
  .app,
  .app.is-collapsed {
    grid-template-columns: minmax(0, 1fr);
  }

  .collapse-toggle {
    display: none;
  }

  .sidebar {
    position: fixed;
    inset: 0 auto 0 0;
    width: min(var(--sidebar-width), 85vw);
    z-index: var(--z-drawer);
    transform: translateX(-100%);
    transition: transform 200ms ease;
    visibility: hidden;
  }

  .sidebar.is-open {
    transform: translateX(0);
    visibility: visible;
    box-shadow: var(--shadow-lg);
  }

  .sidebar-backdrop {
    display: block;
    position: fixed;
    inset: 0;
    z-index: var(--z-backdrop);
    background: rgba(15, 23, 42, 0.5);
  }

  .sidebar-close,
  .menu-button {
    display: inline-flex;
  }

  .nav-link {
    min-height: 2.75rem;
  }

  .topbar {
    flex-wrap: wrap;
    padding: var(--space-3) var(--space-4);
  }

  .main-content {
    padding: var(--space-4) var(--space-4) var(--space-8);
  }
}

@media (prefers-reduced-motion: reduce) {
  .app,
  .sidebar,
  .collapse-chevron {
    transition: none;
  }
}

.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: var(--text-2xl);
  font-weight: 700;
  color: var(--text);
  margin-bottom: var(--space-1);
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--text-muted);
  font-size: var(--text-base);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 17.5rem), 1fr));
  gap: var(--space-6);
  margin-bottom: var(--space-6);
}

.stat-card {
  background: var(--bg-surface);
  padding: var(--space-5);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
  transition: border-color var(--transition), box-shadow var(--transition);
}

.stat-card:hover {
  border-color: var(--border-strong);
  box-shadow: var(--shadow-md);
}

.stat-label {
  color: var(--text-muted);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: var(--text-3xl);
  font-weight: 700;
  color: var(--text);
  letter-spacing: -0.025em;
  font-variant-numeric: tabular-nums;
}

.stat-card.warning .stat-value {
  color: var(--warning);
}

.stat-card.success .stat-value {
  color: var(--success);
}

.stat-card.danger .stat-value {
  color: var(--danger);
}

.stat-card.info .stat-value {
  color: var(--info);
}

.card {
  background: var(--bg-surface);
  border-radius: var(--radius-lg);
  padding: var(--space-5);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
  margin-bottom: var(--space-6);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-4);
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--border);
}

.card-title {
  font-size: var(--text-lg);
  font-weight: 700;
  color: var(--text);
  letter-spacing: -0.025em;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--bg-app);
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}

th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-weight: 600;
  color: var(--text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  white-space: nowrap;
}

td {
  padding: var(--space-3) var(--space-4);
  border-top: 1px solid var(--bg-subtle);
  color: var(--text-body);
  font-size: var(--text-sm);
  font-variant-numeric: tabular-nums;
}

tbody tr {
  transition: background-color var(--transition);
}

tbody tr:hover {
  background: var(--bg-app);
}

.badge {
  display: inline-block;
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-sm);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success,
.badge.increasing {
  background: var(--success-soft);
  color: var(--success-text);
}

.badge.warning,
.badge.medium {
  background: var(--warning-soft);
  color: var(--warning-text);
}

.badge.danger,
.badge.decreasing,
.badge.high {
  background: var(--danger-soft);
  color: var(--danger-text);
}

.badge.info,
.badge.low {
  background: var(--info-soft);
  color: var(--info-text);
}

.badge.stable {
  background: var(--neutral-soft);
  color: var(--neutral-text);
}

.loading {
  text-align: center;
  padding: var(--space-10);
  color: var(--text-muted);
  font-size: var(--text-base);
}

.error {
  background: var(--danger-soft);
  border: 1px solid #fecaca;
  color: var(--danger-text);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
  font-size: var(--text-base);
}
</style>
