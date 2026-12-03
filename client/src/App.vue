<template>
  <div class="app" :class="{ 'sidebar-collapsed': collapsed }">
    <aside
      id="app-sidebar"
      class="sidebar"
      :class="{ 'is-open': drawerOpen }"
      aria-label="Primary"
    >
      <div class="sidebar-brand">
        <span class="brand-mark" aria-hidden="true">{{ brandInitial }}</span>
        <div class="brand-text">
          <div class="brand-name">{{ t('nav.companyName') }}</div>
          <div class="brand-sub">{{ t('nav.subtitle') }}</div>
        </div>
      </div>

      <nav class="sidebar-nav">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          class="nav-link"
          :class="{ active: $route.path === item.path }"
          :title="collapsed ? item.label : undefined"
          :aria-label="collapsed ? item.label : undefined"
          @click="closeDrawer"
        >
          <svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path v-for="d in item.icon" :key="d" :d="d" />
          </svg>
          <span class="nav-label">{{ item.label }}</span>
        </router-link>
      </nav>

      <button
        type="button"
        class="collapse-toggle"
        :aria-expanded="collapsed ? 'false' : 'true'"
        aria-controls="app-sidebar"
        :title="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
        @click="toggleCollapsed"
      >
        <svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path :d="collapsed ? ICONS.expand : ICONS.collapse" />
        </svg>
        <span class="nav-label">Collapse sidebar</span>
      </button>
    </aside>

    <div
      v-if="drawerOpen"
      class="sidebar-backdrop"
      @click="closeDrawer"
    ></div>

    <div class="content-column">
      <header class="topbar">
        <button
          type="button"
          class="menu-button"
          aria-controls="app-sidebar"
          :aria-expanded="drawerOpen ? 'true' : 'false'"
          :aria-label="drawerOpen ? 'Close navigation' : 'Open navigation'"
          @click="toggleDrawer"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path :d="ICONS.menu" />
          </svg>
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
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

const COLLAPSED_STORAGE_KEY = 'sidebar-collapsed'

// Tablet range (768px to just under ICON_RAIL_BELOW) starts with the sidebar as an icon rail
// unless the user has saved a preference. Phones use the drawer, where collapsed state is unused.
const TABLET_MIN_WIDTH = 768
const ICON_RAIL_BELOW = 1200
const ICON_RAIL_QUERY = `(min-width: ${TABLET_MIN_WIDTH}px) and (max-width: ${ICON_RAIL_BELOW - 1}px)`

// Returns true/false when the user has saved a choice, or null when nothing is saved.
// Storage can be unavailable (private mode, disabled cookies). Treat that as "nothing saved".
const readCollapsedPreference = () => {
  try {
    const stored = window.localStorage.getItem(COLLAPSED_STORAGE_KEY)
    if (stored === null) return null
    return stored === 'true'
  } catch (err) {
    return null
  }
}

const getIconRailMedia = () => {
  try {
    return window.matchMedia(ICON_RAIL_QUERY)
  } catch (err) {
    return null
  }
}

const writeCollapsedPreference = (value) => {
  try {
    window.localStorage.setItem(COLLAPSED_STORAGE_KEY, String(value))
  } catch (err) {
    // Ignore: the sidebar still works for this session
  }
}

// 24x24 stroke icons. Each entry is one or more path data strings.
const ICONS = {
  overview: [
    'M4 4h6v7H4z',
    'M14 4h6v4h-6z',
    'M14 11h6v9h-6z',
    'M4 14h6v6H4z'
  ],
  inventory: [
    'M4 7.5 12 3l8 4.5v9L12 21l-8-4.5z',
    'M4 7.5 12 12l8-4.5',
    'M12 12v9'
  ],
  orders: [
    'M9 3.5h6v3H9z',
    'M7 5.5H5.5v15h13v-15H17',
    'M9 11h6',
    'M9 15h6'
  ],
  restocking: [
    'M3 6.5h11v9H3z',
    'M14 9.5h3.5l2.5 3v3h-6',
    'M5.5 18.5a1.5 1.5 0 1 0 3 0a1.5 1.5 0 1 0-3 0',
    'M15.5 18.5a1.5 1.5 0 1 0 3 0a1.5 1.5 0 1 0-3 0'
  ],
  finance: [
    'M4 20h16',
    'M7 16v-5',
    'M12 16V7',
    'M17 16v-3'
  ],
  demand: [
    'M4 17.5 9 12.5l4 4 7-8',
    'M15 8.5h5v5'
  ],
  reports: [
    'M7 3.5h7l4 4v13H7z',
    'M14 3.5v4h4',
    'M10 12h5',
    'M10 16h5'
  ],
  collapse: ['M14.5 6.5 9 12l5.5 5.5'],
  expand: ['M9.5 6.5 15 12l-5.5 5.5'],
  menu: ['M4 7h16', 'M4 12h16', 'M4 17h16']
}

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const route = useRoute()

    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Sidebar state
    const savedPreference = readCollapsedPreference()
    // True once the user has chosen (saved or in-memory). A choice always wins over breakpoint defaults.
    let hasUserChoice = savedPreference !== null
    const iconRailMedia = getIconRailMedia()
    const collapsed = ref(savedPreference ?? (iconRailMedia ? iconRailMedia.matches : false))
    const drawerOpen = ref(false)

    const brandInitial = computed(() => t('nav.companyName').charAt(0))

    const navItems = computed(() => [
      { path: '/', label: t('nav.overview'), icon: ICONS.overview },
      { path: '/inventory', label: t('nav.inventory'), icon: ICONS.inventory },
      { path: '/orders', label: t('nav.orders'), icon: ICONS.orders },
      { path: '/restocking', label: t('nav.restocking'), icon: ICONS.restocking },
      { path: '/spending', label: t('nav.finance'), icon: ICONS.finance },
      { path: '/demand', label: t('nav.demandForecast'), icon: ICONS.demand },
      { path: '/reports', label: 'Reports', icon: ICONS.reports }
    ])

    const toggleCollapsed = () => {
      collapsed.value = !collapsed.value
      hasUserChoice = true
      writeCollapsedPreference(collapsed.value)
    }

    // Follow breakpoint changes only while the user has no saved choice.
    // Not written to storage, so the default keeps tracking the window size.
    const onIconRailChange = (event) => {
      if (!hasUserChoice) {
        collapsed.value = event.matches
      }
    }

    const closeDrawer = () => {
      drawerOpen.value = false
    }

    const toggleDrawer = () => {
      drawerOpen.value = !drawerOpen.value
    }

    // Close the mobile drawer whenever the route changes
    watch(() => route.path, closeDrawer)

    const onKeydown = (event) => {
      if (event.key === 'Escape') closeDrawer()
    }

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
      document.addEventListener('keydown', onKeydown)
      if (iconRailMedia) {
        if (iconRailMedia.addEventListener) {
          iconRailMedia.addEventListener('change', onIconRailChange)
        } else if (iconRailMedia.addListener) {
          iconRailMedia.addListener(onIconRailChange)
        }
      }
    })

    onUnmounted(() => {
      document.removeEventListener('keydown', onKeydown)
      if (iconRailMedia) {
        if (iconRailMedia.removeEventListener) {
          iconRailMedia.removeEventListener('change', onIconRailChange)
        } else if (iconRailMedia.removeListener) {
          iconRailMedia.removeListener(onIconRailChange)
        }
      }
    })

    return {
      t,
      ICONS,
      brandInitial,
      navItems,
      collapsed,
      drawerOpen,
      toggleCollapsed,
      toggleDrawer,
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
/* ------------------------------------------------------------------
   Tokens
   ------------------------------------------------------------------ */
:root {
  --color-sidebar: #0f172a;
  --color-sidebar-hover: #1e293b;
  --color-sidebar-text: #cbd5e1;
  --color-sidebar-muted: #94a3b8;

  --color-page: #f8fafc;
  --color-surface: #ffffff;
  --color-border: #e2e8f0;
  --color-border-subtle: #f1f5f9;
  --color-control-border: #cbd5e1;

  --color-text: #0f172a;
  --color-text-body: #334155;
  --color-text-muted: #64748b;
  --color-focus: #475569;

  --color-success: #059669;
  --color-success-text: #065f46;
  --color-success-bg: #d1fae5;
  --color-success-border: #a7f3d0;

  --color-info: #2563eb;
  --color-info-text: #1e40af;
  --color-info-bg: #dbeafe;

  --color-warning: #d97706;
  --color-warning-text: #92400e;
  --color-warning-strong: #b45309;
  --color-warning-bg: #fef3c7;

  --color-danger: #dc2626;
  --color-danger-text: #991b1b;
  --color-danger-bg: #fee2e2;
  --color-danger-border: #fecaca;

  --radius-card: 10px;
  --radius-control: 6px;
  --radius-pill: 9999px;

  --shadow-popover: 0 4px 12px rgba(15, 23, 42, 0.08);

  --font-sans: 'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif, 'Hiragino Sans', 'Yu Gothic UI', 'Meiryo';
}

/* ------------------------------------------------------------------
   Base
   ------------------------------------------------------------------ */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: var(--font-sans);
  font-size: 14px;
  line-height: 1.5;
  background: var(--color-page);
  color: var(--color-text-body);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

button,
input,
select {
  font: inherit;
  color: inherit;
}

:focus-visible {
  outline: 2px solid var(--color-focus);
  outline-offset: 2px;
}

/* ------------------------------------------------------------------
   Page header
   ------------------------------------------------------------------ */
.page-header {
  margin-bottom: 24px;
}

.page-header h2 {
  font-size: 28px;
  font-weight: 600;
  line-height: 1.25;
  letter-spacing: -0.01em;
  color: var(--color-text);
  margin-bottom: 4px;
}

.page-header p {
  font-size: 14px;
  color: var(--color-text-muted);
}

/* ------------------------------------------------------------------
   Stats
   ------------------------------------------------------------------ */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(200px, 100%), 1fr));
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
  padding: 16px 24px;
  min-width: 0;
}

.stat-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--color-text-muted);
  margin-bottom: 8px;
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  line-height: 1.2;
  letter-spacing: -0.01em;
  color: var(--color-text);
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}

.stat-card.info .stat-value {
  color: var(--color-info);
}

.stat-card.success .stat-value {
  color: var(--color-success);
}

.stat-card.warning .stat-value {
  color: var(--color-warning-strong);
}

.stat-card.danger .stat-value {
  color: var(--color-danger);
}

/* ------------------------------------------------------------------
   Cards
   ------------------------------------------------------------------ */
.card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
  margin-bottom: 24px;
  min-width: 0;
}

.card-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 16px 24px;
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  line-height: 1.4;
  color: var(--color-text);
  margin: 0;
}

.card-body {
  padding: 24px;
}

/* ------------------------------------------------------------------
   Tables
   ------------------------------------------------------------------ */
.table-container {
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}

table {
  width: 100%;
  border-collapse: collapse;
}

th {
  text-align: left;
  padding: 8px 16px;
  font-size: 13px;
  font-weight: 500;
  color: var(--color-text-muted);
  background: var(--color-page);
  border-bottom: 1px solid var(--color-border);
}

td {
  padding: 12px 16px;
  font-size: 14px;
  color: var(--color-text-body);
  border-bottom: 1px solid var(--color-border-subtle);
  vertical-align: middle;
  font-variant-numeric: tabular-nums;
}

tbody tr:last-child td {
  border-bottom: none;
}

th:first-child,
td:first-child {
  padding-left: 24px;
  white-space: nowrap;
}

th:last-child,
td:last-child {
  padding-right: 24px;
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--color-page);
}

.clickable-row {
  cursor: pointer;
}

.clickable-row:hover {
  background: var(--color-border-subtle);
}

/* ------------------------------------------------------------------
   Badges (status colors only)
   ------------------------------------------------------------------ */
.badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  font-size: 13px;
  font-weight: 500;
  line-height: 20px;
  white-space: nowrap;
}

.badge.success,
.badge.increasing {
  background: var(--color-success-bg);
  color: var(--color-success-text);
}

.badge.warning,
.badge.medium {
  background: var(--color-warning-bg);
  color: var(--color-warning-text);
}

.badge.danger,
.badge.decreasing,
.badge.high {
  background: var(--color-danger-bg);
  color: var(--color-danger-text);
}

.badge.info,
.badge.low {
  background: var(--color-info-bg);
  color: var(--color-info-text);
}

.badge.stable {
  background: var(--color-border);
  color: var(--color-text-body);
}

/* ------------------------------------------------------------------
   States
   ------------------------------------------------------------------ */
.loading {
  padding: 32px 24px;
  text-align: center;
  font-size: 14px;
  color: var(--color-text-muted);
}

.error {
  padding: 16px 24px;
  margin-bottom: 24px;
  border: 1px solid var(--color-danger-border);
  border-radius: var(--radius-card);
  background: var(--color-danger-bg);
  color: var(--color-danger-text);
  font-size: 14px;
  overflow-wrap: anywhere;
}

.empty-state {
  padding: 32px 24px;
  text-align: center;
  font-size: 14px;
  color: var(--color-text-muted);
}

@media (prefers-reduced-motion: reduce) {
  tbody tr {
    transition: none;
  }
}
</style>

<style scoped>
/* ------------------------------------------------------------------
   Shell: sidebar, drawer, top bar
   ------------------------------------------------------------------ */
.app {
  display: flex;
  min-height: 100vh;
}

/* Phone: off-canvas drawer */
.sidebar {
  position: fixed;
  top: 0;
  bottom: 0;
  left: 0;
  z-index: 300;
  width: 240px;
  display: flex;
  flex-direction: column;
  background: var(--color-sidebar);
  color: var(--color-sidebar-text);
  overflow-y: auto;
  transform: translateX(-100%);
  transition: transform 150ms ease;
}

.sidebar.is-open {
  transform: translateX(0);
}

.sidebar-backdrop {
  position: fixed;
  inset: 0;
  z-index: 250;
  background: rgba(15, 23, 42, 0.5);
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  min-height: 56px;
}

.brand-mark {
  flex-shrink: 0;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  background: #e2e8f0;
  color: var(--color-sidebar);
  font-size: 14px;
  font-weight: 600;
}

.brand-text {
  min-width: 0;
}

.brand-name {
  font-size: 14px;
  font-weight: 600;
  color: #f8fafc;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-sub {
  font-size: 13px;
  color: var(--color-sidebar-muted);
  line-height: 1.3;
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 8px;
  flex: 1;
}

.nav-link,
.collapse-toggle {
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 40px;
  padding: 8px 12px;
  border: none;
  border-radius: var(--radius-control);
  background: transparent;
  color: var(--color-sidebar-text);
  font-size: 14px;
  font-weight: 500;
  text-decoration: none;
  cursor: pointer;
  white-space: nowrap;
}

.nav-link:hover,
.collapse-toggle:hover {
  background: var(--color-sidebar-hover);
  color: #ffffff;
}

.nav-link.active {
  background: var(--color-sidebar-hover);
  color: #ffffff;
}

.nav-link:focus-visible,
.collapse-toggle:focus-visible {
  outline-color: var(--color-sidebar-muted);
}

.nav-icon {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.75;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.nav-label {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
}

.collapse-toggle {
  display: none;
  margin: 8px;
  margin-top: auto;
  color: var(--color-sidebar-muted);
}

.menu-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  background: #ffffff;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-control);
  color: var(--color-text-body);
  cursor: pointer;
}

.menu-button:hover {
  background: var(--color-page);
}

.menu-button svg {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.75;
  stroke-linecap: round;
}

.content-column {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.topbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 16px;
  min-height: 56px;
  padding: 8px 16px;
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-left: auto;
  flex-shrink: 0;
  order: 1;
}

.main-content {
  flex: 1;
  width: 100%;
  max-width: 1200px;
  min-width: 0;
  margin: 0 auto;
  padding: 24px 16px;
}

/* Tablet and up: fixed sidebar, sticky top bar */
@media (min-width: 768px) {
  .app {
    --sidebar-width: 240px;
  }

  .app.sidebar-collapsed {
    --sidebar-width: 72px;
  }

  .sidebar {
    position: sticky;
    top: 0;
    left: auto;
    align-self: flex-start;
    height: 100vh;
    flex: 0 0 var(--sidebar-width);
    width: var(--sidebar-width);
    transform: none;
    transition: width 150ms ease, flex-basis 150ms ease;
  }

  .sidebar-backdrop,
  .menu-button {
    display: none;
  }

  .collapse-toggle {
    display: flex;
  }

  .topbar {
    position: sticky;
    top: 0;
    z-index: 100;
    flex-wrap: nowrap;
    padding: 8px 32px;
  }

  .topbar-actions {
    order: 0;
  }

  .main-content {
    padding: 32px;
  }

  .sidebar-brand {
    padding: 16px 16px;
  }

  .app.sidebar-collapsed .sidebar-brand {
    justify-content: center;
    padding: 16px 0;
  }

  .app.sidebar-collapsed .brand-text,
  .app.sidebar-collapsed .nav-label {
    display: none;
  }

  .app.sidebar-collapsed .nav-link,
  .app.sidebar-collapsed .collapse-toggle {
    justify-content: center;
    padding: 8px 0;
  }
}

@media (min-width: 768px) and (prefers-reduced-motion: reduce) {
  .sidebar {
    transition: none;
  }
}

@media (max-width: 767px) {
  .sidebar {
    transition: transform 150ms ease;
  }

  .topbar-actions {
    order: 1;
  }
}

@media (prefers-reduced-motion: reduce) {
  .sidebar {
    transition: none;
  }
}
</style>
