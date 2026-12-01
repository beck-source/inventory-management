<template>
  <div class="app-shell" data-sidebar="dark" :data-collapsed="sidebarCollapsed">
    <Sidebar
      :open="sidebarOpen"
      :collapsed="sidebarCollapsed"
      @close="sidebarOpen = false"
      @toggle="toggleSidebar"
    >
      <template #footer>
        <LanguageSwitcher :class="{ 'is-collapsed': sidebarCollapsed }" />
        <ProfileMenu
          :class="{ 'is-collapsed': sidebarCollapsed }"
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </template>
    </Sidebar>

    <div class="app-main">
      <!-- Mobile-only bar that exposes the drawer toggle -->
      <div class="mobile-bar">
        <button
          class="icon-btn"
          aria-label="Open navigation"
          aria-controls="app-sidebar"
          :aria-expanded="sidebarOpen"
          @click="sidebarOpen = true"
        >
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>
        </button>
        <span class="mobile-title">{{ t('nav.companyName') }}</span>
      </div>

      <div class="app-content">
        <FilterBar />
        <main class="main-content">
          <router-view />
        </main>
      </div>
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
import { ref, onMounted, onBeforeUnmount, computed } from 'vue'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import Sidebar from './components/Sidebar.vue'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

const SIDEBAR_STORAGE_KEY = 'sidebar-collapsed'

export default {
  name: 'App',
  components: {
    Sidebar,
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const sidebarOpen = ref(false)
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

    // Desktop sidebar collapse. userChoice (manual, persisted) wins over autoCollapsed (mid-size screens).
    // Storage can be blocked, so every access is guarded and the UI works without it.
    const readStoredChoice = () => {
      try {
        const stored = localStorage.getItem(SIDEBAR_STORAGE_KEY)
        return stored === '1' ? true : stored === '0' ? false : null
      } catch (err) {
        return null
      }
    }
    const userChoice = ref(readStoredChoice())

    const autoQuery = typeof window !== 'undefined' && window.matchMedia
      ? window.matchMedia('(min-width: 901px) and (max-width: 1200px)')
      : null
    const autoCollapsed = ref(autoQuery ? autoQuery.matches : false)
    const onAutoChange = (event) => {
      autoCollapsed.value = event.matches
    }
    if (autoQuery) autoQuery.addEventListener('change', onAutoChange)
    onBeforeUnmount(() => {
      if (autoQuery) autoQuery.removeEventListener('change', onAutoChange)
    })

    const sidebarCollapsed = computed(() => userChoice.value ?? autoCollapsed.value)

    const toggleSidebar = () => {
      userChoice.value = !sidebarCollapsed.value
      try {
        localStorage.setItem(SIDEBAR_STORAGE_KEY, userChoice.value ? '1' : '0')
      } catch (err) {
        // Storage unavailable: the choice still applies for this session
      }
    }

    return {
      t,
      sidebarOpen,
      sidebarCollapsed,
      toggleSidebar,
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
/*
 * Design tokens. Sidebar is dark (sidebar=dark) and accent is #86BC25.
 * #86BC25 is too light for white text (about 2.3:1), so:
 *  - text/icons placed ON the accent use --accent-contrast (dark slate)
 *  - accent-colored text on light surfaces uses --accent-text (5.9:1 on white)
 */
:root {
  --accent: #86bc25;
  --accent-hover: color-mix(in srgb, var(--accent) 88%, black);
  --accent-soft: color-mix(in srgb, var(--accent) 14%, white);
  --accent-contrast: #0f172a;
  --accent-text: #476f10;

  --bg: #f8fafc;
  --surface: #ffffff;
  --surface-muted: #f1f5f9;
  --border: #e2e8f0;
  --text: #0f172a;
  --text-muted: #64748b;

  --success: #16a34a;
  --info: #2563eb;
  --warning: #ca8a04;
  --danger: #dc2626;
  --success-soft: color-mix(in srgb, var(--success) 12%, white);
  --info-soft: color-mix(in srgb, var(--info) 12%, white);
  --warning-soft: color-mix(in srgb, var(--warning) 14%, white);
  --danger-soft: color-mix(in srgb, var(--danger) 12%, white);
  /* Darker shades of the status colors for text on the -soft backgrounds (4.5:1+) */
  --success-text: #166534;
  --info-text: #1d4ed8;
  --warning-text: #854d0e;
  --danger-text: #b91c1c;

  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 24px;
  --space-6: 32px;
  --space-7: 48px;

  --font: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
  --text-xs: 12px;
  --text-sm: 14px;
  --text-base: 15px;
  --text-lg: 18px;
  --text-xl: 24px;
  --weight-medium: 500;
  --weight-semibold: 600;

  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);
  --focus-ring: 0 0 0 3px color-mix(in srgb, var(--accent) 45%, transparent);

  --sidebar-width: 240px;
  --sidebar-width-collapsed: 64px;
  --content-max: 1440px;

  /* Dark sidebar (applied by default; the shell also sets data-sidebar="dark") */
  --sidebar-bg: #0f172a;
  --sidebar-border: #1e293b;
  --sidebar-text: #94a3b8;
  --sidebar-text-active: #ffffff;
  --sidebar-item-hover: #1e293b;
  --sidebar-item-active: color-mix(in srgb, var(--accent) 22%, #0f172a);
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: var(--font);
  font-size: var(--text-base);
  line-height: 1.5;
  background: var(--bg);
  color: var(--text);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* Keyboard focus must stay visible everywhere */
:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* ---------- App shell ---------- */
.app-shell {
  display: flex;
  min-height: 100vh;
  background: var(--bg);
}

.app-main {
  flex: 1;
  margin-left: var(--sidebar-width);
  /* min-width: 0 lets wide tables/charts shrink instead of forcing page-wide horizontal scroll */
  min-width: 0;
  transition: margin-left 0.2s ease;
}

/* Collapsed rail only applies on desktop; the <=900px drawer ignores it */
@media (min-width: 901px) {
  .app-shell[data-collapsed="true"] .app-main {
    margin-left: var(--sidebar-width-collapsed);
  }
}

@media (prefers-reduced-motion: reduce) {
  .app-main {
    transition: none;
  }
}

.app-content {
  padding: var(--space-5) var(--space-6);
  max-width: var(--content-max);
  margin: 0 auto;
}

.main-content {
  width: 100%;
}

.mobile-bar {
  display: none;
}

.icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  color: var(--text);
  cursor: pointer;
}

.icon-btn:hover {
  background: var(--surface-muted);
}

@media (max-width: 900px) {
  .app-main {
    margin-left: 0;
  }

  .mobile-bar {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    padding: var(--space-3) var(--space-4);
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    /* Keep the hamburger reachable while scrolling; sits below the drawer (40) and scrim (30) */
    position: sticky;
    top: 0;
    z-index: 20;
  }

  .mobile-title {
    font-size: var(--text-base);
    font-weight: var(--weight-semibold);
    color: var(--text);
  }

  .app-content {
    padding: var(--space-4);
  }
}

/* ---------- Page header ---------- */
.page-header {
  margin-bottom: var(--space-5);
}

.page-header h2 {
  font-size: var(--text-xl);
  font-weight: var(--weight-semibold);
  color: var(--text);
  margin-bottom: var(--space-1);
  letter-spacing: -0.02em;
}

.page-header p {
  color: var(--text-muted);
  font-size: var(--text-sm);
}

/* ---------- Stat tiles ---------- */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-5);
}

.stat-card {
  background: var(--surface);
  padding: var(--space-4) var(--space-5);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
  transition: box-shadow 0.2s ease, border-color 0.2s ease;
}

.stat-card:hover {
  border-color: #cbd5e1;
  box-shadow: var(--shadow-md);
}

.stat-label {
  color: var(--text-muted);
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: var(--text-xl);
  font-weight: var(--weight-semibold);
  color: var(--text);
  letter-spacing: -0.02em;
}

.stat-card.warning .stat-value {
  color: var(--warning-text);
}

.stat-card.success .stat-value {
  color: var(--success-text);
}

.stat-card.danger .stat-value {
  color: var(--danger-text);
}

.stat-card.info .stat-value {
  color: var(--info-text);
}

/* ---------- Cards ---------- */
.card {
  background: var(--surface);
  border-radius: var(--radius-lg);
  padding: var(--space-5);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
  margin-bottom: var(--space-5);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--border);
}

.card-title {
  font-size: var(--text-lg);
  font-weight: var(--weight-semibold);
  color: var(--text);
  letter-spacing: -0.01em;
}

/* ---------- Tables ---------- */
.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--surface-muted);
}

th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-weight: var(--weight-semibold);
  color: var(--text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  white-space: nowrap;
}

td {
  padding: var(--space-3) var(--space-4);
  border-bottom: 1px solid var(--border);
  color: var(--text);
  font-size: var(--text-sm);
}

/* Bold cells hold IDs, SKUs and amounts; with the sidebar the content area is narrower,
   and without this they break at hyphens (e.g. "TMP-" / "201"). Wide tables scroll
   inside .table-container instead. */
td > strong {
  white-space: nowrap;
}

tbody tr:last-child td {
  border-bottom: none;
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--surface-muted);
}

/* ---------- Badges ---------- */
.badge {
  display: inline-block;
  padding: 2px var(--space-2);
  border-radius: 999px;
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  text-transform: uppercase;
  letter-spacing: 0.025em;
  white-space: nowrap;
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

/* Neutral: stable has no status meaning, so it stays slate rather than a status color */
.badge.stable {
  background: var(--surface-muted);
  color: #475569;
}

/* ---------- States ---------- */
.loading {
  text-align: center;
  padding: var(--space-6);
  color: var(--text-muted);
  font-size: var(--text-sm);
}

.error {
  background: var(--danger-soft);
  border: 1px solid color-mix(in srgb, var(--danger) 30%, white);
  color: var(--danger-text);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
  font-size: var(--text-sm);
}
</style>
