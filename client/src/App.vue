<template>
  <div class="app" :class="{ 'sidebar-collapsed': collapsed || overlayOpen }">
    <aside id="app-sidebar" class="sidebar" :class="{ open: mobileOpen, overlay: overlayOpen }">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true">{{ companyInitial }}</span>
        <span class="brand-text">
          <span class="brand-name">{{ t('nav.companyName') }}</span>
          <span class="brand-sub">{{ t('nav.subtitle') }}</span>
        </span>
      </div>

      <nav class="side-nav" :aria-label="t('nav.primary')">
        <div v-for="group in navGroups" :key="group.id" class="nav-group">
          <div class="nav-group-label">{{ t(group.labelKey) }}</div>
          <router-link
            v-for="item in group.items"
            :key="item.to"
            :to="item.to"
            class="nav-link"
            :class="{ active: isActive(item.to) }"
            :aria-current="isActive(item.to) ? 'page' : undefined"
            :title="collapsed ? t(item.labelKey) : undefined"
            :aria-label="collapsed ? t(item.labelKey) : undefined"
            @click="closeMobile"
          >
            <svg class="nav-icon" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path :d="item.icon" />
            </svg>
            <span class="nav-label">{{ t(item.labelKey) }}</span>
          </router-link>
        </div>
      </nav>
    </aside>

    <div v-if="mobileOpen || overlayOpen" class="backdrop" @click="closeMobile"></div>

    <div class="main-col">
      <header class="topbar">
        <button
          type="button"
          class="icon-btn toggle-desktop"
          :aria-label="collapsed ? t('nav.expand') : t('nav.collapse')"
          :title="collapsed ? t('nav.expand') : t('nav.collapse')"
          :aria-expanded="!collapsed"
          aria-controls="app-sidebar"
          @click="toggleCollapsed"
        >
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M4 5h16v14H4z M9 5v14" />
          </svg>
        </button>
        <button
          type="button"
          class="icon-btn toggle-mobile"
          :aria-label="t('nav.openMenu')"
          :aria-expanded="mobileOpen"
          aria-controls="app-sidebar"
          @click="mobileOpen = true"
        >
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M4 6h16 M4 12h16 M4 18h16" />
          </svg>
        </button>

        <div class="topbar-title">{{ pageTitle }}</div>

        <div class="topbar-filters">
          <FilterBar />
        </div>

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
import { ref, onMounted, onUnmounted, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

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

    // Sidebar state. Collapsed is persisted; storage may throw (private mode, blocked), so guard both ways.
    const STORAGE_KEY = 'sidebar-collapsed'
    const readCollapsed = () => {
      try { return localStorage.getItem(STORAGE_KEY) === '1' } catch (e) { return false }
    }
    // userCollapsed is the persisted manual choice (only meaningful above 1200px and never
    // overwritten by the automatic rule). Medium widths (961-1200px) are icons-only by default;
    // overlayExpanded lets the toggle open the labels temporarily on top of the content.
    const userCollapsed = ref(readCollapsed())
    const overlayExpanded = ref(false)
    const mobileOpen = ref(false)

    const mqMobile = window.matchMedia('(max-width: 960px)')
    const mqNarrow = window.matchMedia('(max-width: 1200px)')
    const isMobile = ref(mqMobile.matches)
    const isNarrow = ref(mqNarrow.matches)

    const onMobileChange = (e) => {
      isMobile.value = e.matches
      if (!e.matches) mobileOpen.value = false
    }
    const onNarrowChange = (e) => {
      isNarrow.value = e.matches
      overlayExpanded.value = false
    }

    // Final state: drawer always shows labels; medium width follows overlay; wide follows user choice.
    const collapsed = computed(() => {
      if (isMobile.value) return false
      if (isNarrow.value) return !overlayExpanded.value
      return userCollapsed.value
    })
    const overlayOpen = computed(() => !isMobile.value && isNarrow.value && overlayExpanded.value)

    const toggleCollapsed = () => {
      if (isNarrow.value) {
        overlayExpanded.value = !overlayExpanded.value
        return
      }
      userCollapsed.value = !userCollapsed.value
      try { localStorage.setItem(STORAGE_KEY, userCollapsed.value ? '1' : '0') } catch (e) { /* ignore */ }
    }
    const closeMobile = () => {
      mobileOpen.value = false
      overlayExpanded.value = false
    }
    const onKeydown = (e) => { if (e.key === 'Escape') closeMobile() }

    // Paths and icon geometry (24x24 viewBox, stroked); sections encode meaning: running the floor vs planning ahead.
    const navGroups = [
      {
        id: 'operations',
        labelKey: 'nav.groupOperations',
        items: [
          { to: '/', labelKey: 'nav.overview', icon: 'M4 4h7v8H4z M13 4h7v5h-7z M13 11h7v9h-7z M4 14h7v6H4z' },
          { to: '/inventory', labelKey: 'nav.inventory', icon: 'M21 8l-9-5-9 5 9 5 9-5z M3 8v8l9 5 9-5V8 M12 13v8' },
          { to: '/orders', labelKey: 'nav.orders', icon: 'M9 4h6v3H9z M7 5.5H6a1 1 0 00-1 1V20a1 1 0 001 1h12a1 1 0 001-1V6.5a1 1 0 00-1-1h-1 M9 12h6 M9 16h4' },
          { to: '/restocking', labelKey: 'nav.restocking', icon: 'M20 11a8 8 0 00-14.9-3 M4 4v4h4 M4 13a8 8 0 0014.9 3 M20 20v-4h-4' },
          { to: '/backlog', labelKey: 'nav.backlog', icon: 'M5 4h14v4H5z M5 10h14v4H5z M5 16h9v4H5z' }
        ]
      },
      {
        id: 'planning',
        labelKey: 'nav.groupPlanning',
        items: [
          { to: '/demand', labelKey: 'nav.demandForecast', icon: 'M3 17l6-6 4 4 8-8 M15 7h6v6' },
          { to: '/spending', labelKey: 'nav.finance', icon: 'M12 3a9 9 0 100 18 9 9 0 000-18z M12 7v10 M15 9.5c-.5-1-1.5-1.5-3-1.5s-3 .8-3 2 1.2 1.6 3 2 3 .8 3 2-1.5 2-3 2-2.5-.5-3-1.5' },
          { to: '/reports', labelKey: 'nav.reports', icon: 'M6 3h9l4 4v14H6z M15 3v4h4 M9 17v-3 M12 17v-5 M15 17v-2' }
        ]
      }
    ]
    const flatNav = navGroups.flatMap(g => g.items)
    const pageTitle = computed(() => {
      const match = flatNav.find(i => i.to === route.path)
      return match ? t(match.labelKey) : ''
    })
    const isActive = (to) => route.path === to
    const companyInitial = computed(() => (t('nav.companyName') || '').charAt(0))

    watch(() => route.path, closeMobile)
    onMounted(() => {
      window.addEventListener('keydown', onKeydown)
      mqMobile.addEventListener('change', onMobileChange)
      mqNarrow.addEventListener('change', onNarrowChange)
    })
    onUnmounted(() => {
      window.removeEventListener('keydown', onKeydown)
      mqMobile.removeEventListener('change', onMobileChange)
      mqNarrow.removeEventListener('change', onNarrowChange)
    })

    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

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

    onMounted(loadTasks)

    return {
      t,
      collapsed,
      overlayOpen,
      mobileOpen,
      toggleCollapsed,
      closeMobile,
      navGroups,
      pageTitle,
      isActive,
      companyInitial,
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
/* ---------- Design tokens ---------- */
:root {
  --ground: #f3f2ee;
  --surface: #ffffff;
  --ink: #1c2430;
  --ink-muted: #64748b;
  --line: #e3e1da;
  --sidebar: #17232f;
  --sidebar-ink: #c9d3dd;
  --signal: #d99a00;
  --signal-strong: #bf8700;

  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 24px;
  --space-6: 32px;
  --space-7: 40px;
  --space-8: 48px;

  --radius-card: 8px;
  --radius-control: 6px;
  --radius-badge: 4px;
  --shadow-float: 0 8px 24px rgba(23, 35, 47, 0.14);

  --sidebar-w: 248px;
  --sidebar-w-collapsed: 68px;
  --topbar-h: 56px;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', 'Hiragino Sans', 'Yu Gothic UI', Meiryo, sans-serif;
  font-size: 14px;
  background: var(--ground);
  color: var(--ink);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

:focus-visible {
  outline: 2px solid var(--signal);
  outline-offset: 2px;
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    transition: none !important;
    animation: none !important;
  }
}

/* ---------- Shell ---------- */
.app {
  min-height: 100vh;
}

.sidebar {
  position: fixed;
  top: 0;
  bottom: 0;
  left: 0;
  width: var(--sidebar-w);
  background: var(--sidebar);
  color: var(--sidebar-ink);
  display: flex;
  flex-direction: column;
  overflow-x: hidden;
  overflow-y: auto;
  z-index: 200;
  transition: width 160ms ease, transform 160ms ease, visibility 160ms;
}

.app.sidebar-collapsed .sidebar {
  width: var(--sidebar-w-collapsed);
}

/* Temporary expansion at medium widths floats over the content instead of pushing it */
.app .sidebar.overlay,
.app.sidebar-collapsed .sidebar.overlay {
  width: var(--sidebar-w);
  box-shadow: var(--shadow-float);
}

.brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: var(--topbar-h);
  padding: 0 var(--space-4);
  flex-shrink: 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.brand-mark {
  width: 36px;
  height: 36px;
  flex-shrink: 0;
  border-radius: var(--radius-control);
  background: #f3f2ee;
  color: var(--sidebar);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  font-size: 16px;
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  line-height: 1.25;
}

.brand-name {
  color: #ffffff;
  font-size: 14px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-sub {
  font-size: 12px;
  color: var(--sidebar-ink);
  opacity: 0.7;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.side-nav {
  padding: var(--space-3) var(--space-3) var(--space-5);
}

.nav-group + .nav-group {
  margin-top: var(--space-4);
}

.nav-group-label {
  padding: var(--space-2) var(--space-3);
  font-size: 12px;
  font-weight: 500;
  color: var(--sidebar-ink);
  opacity: 0.6;
  white-space: nowrap;
}

.nav-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  margin-bottom: 2px;
  border-radius: 6px;
  color: var(--sidebar-ink);
  text-decoration: none;
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
}

.nav-link:hover {
  background: rgba(255, 255, 255, 0.06);
  color: #ffffff;
}

.nav-link.active {
  background: rgba(255, 255, 255, 0.09);
  color: #ffffff;
}

/* The one memorable element: amber marker on the active item, flush with the sidebar edge */
.nav-link.active::before {
  content: '';
  position: absolute;
  left: -12px;
  top: 8px;
  bottom: 8px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--signal);
}

.nav-icon {
  flex-shrink: 0;
}

/* Icons-only state (not applied while the medium-width overlay is open) */
.app.sidebar-collapsed .sidebar:not(.overlay) .brand {
  padding: 0;
  justify-content: center;
}

.app.sidebar-collapsed .sidebar:not(.overlay) .brand-text {
  display: none;
}

.app.sidebar-collapsed .sidebar:not(.overlay) .nav-group-label {
  /* Hidden label; keep a thin rule so the two groups still read as separate */
  height: 1px;
  padding: 0;
  margin: var(--space-2) var(--space-2);
  background: rgba(255, 255, 255, 0.1);
  font-size: 0;
  overflow: hidden;
}

.app.sidebar-collapsed .sidebar:not(.overlay) .nav-group + .nav-group {
  margin-top: var(--space-2);
}

.app.sidebar-collapsed .sidebar:not(.overlay) .nav-link {
  justify-content: center;
  padding: 0;
}

/* Visually hidden but still part of the accessible name */
.app.sidebar-collapsed .sidebar:not(.overlay) .nav-label {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

.backdrop {
  position: fixed;
  inset: 0;
  background: rgba(23, 35, 47, 0.45);
  z-index: 150;
}

.main-col {
  margin-left: var(--sidebar-w);
  min-width: 0;
  transition: margin-left 160ms ease;
}

.app.sidebar-collapsed .main-col {
  margin-left: var(--sidebar-w-collapsed);
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 100;
  min-height: var(--topbar-h);
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-5);
  background: var(--surface);
  border-bottom: 1px solid var(--line);
}

.topbar-title {
  font-size: 16px;
  font-weight: 600;
  white-space: nowrap;
  min-width: 0;
}

.topbar-filters {
  flex: 1;
  min-width: 0;
  display: flex;
  justify-content: flex-start;
  margin-left: var(--space-3);
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin-left: auto;
}

.icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  flex-shrink: 0;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-control);
  color: var(--ink-muted);
  cursor: pointer;
}

.icon-btn:hover {
  background: var(--ground);
  color: var(--ink);
}

.toggle-mobile {
  display: none;
}

.main-content {
  max-width: 1600px;
  width: 100%;
  margin: 0 auto;
  padding: var(--space-5) var(--space-6);
}

@media (max-width: 960px) {
  .sidebar {
    width: var(--sidebar-w);
    transform: translateX(-100%);
    visibility: hidden;
  }

  .sidebar.open {
    transform: none;
    visibility: visible;
    box-shadow: var(--shadow-float);
  }

  .main-col,
  .app.sidebar-collapsed .main-col {
    margin-left: 0;
  }

  .toggle-desktop {
    display: none;
  }

  .toggle-mobile {
    display: inline-flex;
  }

  .topbar {
    position: static;
    padding: var(--space-2) var(--space-4);
  }

  .topbar-filters {
    order: 5;
    flex-basis: 100%;
    margin-left: 0;
  }

  .main-content {
    padding: var(--space-4);
  }
}

/* ---------- Page and cards ---------- */
.page-header {
  margin-bottom: var(--space-5);
}

.page-header h2 {
  font-size: 24px;
  font-weight: 600;
  line-height: 1.25;
  color: var(--ink);
  margin-bottom: var(--space-1);
}

.page-header p {
  color: var(--ink-muted);
  font-size: 14px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-5);
}

.card {
  background: var(--surface);
  border-radius: var(--radius-card);
  padding: var(--space-5);
  border: 1px solid var(--line);
  margin-bottom: var(--space-4);
}

.stat-card {
  background: var(--surface);
  padding: var(--space-4) var(--space-5);
  border-radius: var(--radius-card);
  border: 1px solid var(--line);
  border-left: 3px solid var(--line);
  font-variant-numeric: tabular-nums;
}

/* Status shows as the left edge only; value text stays ink */
.stat-card.warning { border-left-color: #ea580c; }
.stat-card.success { border-left-color: #059669; }
.stat-card.danger { border-left-color: #dc2626; }
.stat-card.info { border-left-color: #2563eb; }

.stat-label {
  color: var(--ink-muted);
  font-size: 13px;
  font-weight: 400;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  line-height: 1.2;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--line);
}

/* A header without a title has nothing to separate */
.card-header:not(:has(.card-title)) {
  border-bottom: 0;
  padding-bottom: 0;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--ink);
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-variant-numeric: tabular-nums;
}

thead {
  background: var(--ground);
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

th {
  text-align: left;
  padding: var(--space-2) var(--space-3);
  font-weight: 500;
  color: var(--ink-muted);
  font-size: 13px;
}

td {
  padding: var(--space-2) var(--space-3);
  border-top: 1px solid var(--line);
  color: var(--ink);
  font-size: 14px;
}

tbody tr:hover {
  background: #faf9f6;
}

/* ---------- Badges ---------- */
.badge {
  display: inline-block;
  padding: 2px var(--space-2);
  border-radius: var(--radius-badge);
  font-size: 12px;
  font-weight: 500;
  line-height: 1.5;
}

.badge.success,
.badge.increasing { background: #dcf5e8; color: #065f46; }

.badge.warning,
.badge.medium { background: #fde8d0; color: #92400e; }

.badge.danger,
.badge.decreasing,
.badge.high { background: #fcdcdc; color: #991b1b; }

.badge.info,
.badge.low { background: #dde9fb; color: #1e40af; }

.badge.stable { background: #e4e6f7; color: #3730a3; }

/* ---------- Buttons and inputs ---------- */
.btn-primary,
.btn-secondary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  height: 36px;
  padding: 0 var(--space-4);
  border-radius: var(--radius-control);
  font-family: inherit;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}

.btn-primary {
  background: var(--signal);
  border: 1px solid var(--signal);
  color: var(--ink);
}

.btn-primary:hover:not(:disabled) {
  background: var(--signal-strong);
  border-color: var(--signal-strong);
}

.btn-secondary {
  background: var(--surface);
  border: 1px solid var(--line);
  color: var(--ink);
}

.btn-secondary:hover:not(:disabled) {
  background: var(--ground);
}

.btn-primary:disabled,
.btn-secondary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

select,
input[type='text'],
input[type='search'],
input[type='number'],
input[type='date'] {
  height: 36px;
  padding: 0 var(--space-3);
  border: 1px solid var(--line);
  border-radius: var(--radius-control);
  background: var(--surface);
  color: var(--ink);
  font-family: inherit;
  font-size: 14px;
}

select:hover,
input:hover {
  border-color: #c9c6bb;
}

input[type='range'] {
  accent-color: var(--signal);
}

.loading {
  text-align: center;
  padding: var(--space-7);
  color: var(--ink-muted);
  font-size: 14px;
}

.error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  padding: var(--space-4);
  border-radius: var(--radius-card);
  margin: var(--space-4) 0;
  font-size: 14px;
}

</style>
