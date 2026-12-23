<template>
  <div class="app-shell">
    <AppSidebar
      ref="sidebar"
      :collapsed="!isDrawer && collapsed"
      :is-drawer="isDrawer"
      :open="drawerOpen"
      @close="closeDrawer"
      @navigate="closeDrawer"
      @toggle-collapse="toggleCollapse"
    />
    <div v-if="isDrawer && drawerOpen" class="drawer-backdrop" @click="closeDrawer"></div>

    <!-- inert while the drawer is open so focus and clicks cannot reach the page behind it -->
    <div class="app-main" :inert="isDrawer && drawerOpen">
      <AppTopbar
        ref="topbar"
        :show-menu-button="isDrawer"
        :menu-open="drawerOpen"
        @open-menu="openDrawer"
        @show-profile-details="showProfileDetails = true"
        @show-tasks="showTasks = true"
      />
      <FilterBar />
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
import { ref, onMounted, onUnmounted, computed, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import AppSidebar from './components/AppSidebar.vue'
import AppTopbar from './components/AppTopbar.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    AppSidebar,
    AppTopbar,
    ProfileDetailsModal,
    TasksModal
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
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

    // Sidebar state: a persisted collapse preference on desktop, an off-canvas drawer below 1024px
    const COLLAPSE_KEY = 'app-sidebar-collapsed'
    const drawerQuery = window.matchMedia('(max-width: 1023px)')
    const isDrawer = ref(drawerQuery.matches)
    const collapsed = ref(localStorage.getItem(COLLAPSE_KEY) === 'true')
    const drawerOpen = ref(false)
    const sidebar = ref(null)
    const topbar = ref(null)
    const route = useRoute()

    const toggleCollapse = () => {
      collapsed.value = !collapsed.value
      localStorage.setItem(COLLAPSE_KEY, String(collapsed.value))
    }

    const openDrawer = async () => {
      drawerOpen.value = true
      await nextTick()
      sidebar.value.focusFirst()
    }

    const closeDrawer = async () => {
      if (!drawerOpen.value) return
      drawerOpen.value = false
      // Wait for inert to be removed, otherwise the menu button cannot take focus
      await nextTick()
      topbar.value.focusMenuButton()
    }

    const handleKeydown = (event) => {
      if (event.key === 'Escape') closeDrawer()
    }

    // Leaving the mobile breakpoint must not leave the drawer (and inert page) stuck open
    const handleBreakpoint = (event) => {
      isDrawer.value = event.matches
      drawerOpen.value = false
    }

    // Covers navigation that does not come from a sidebar click (back button, in-page links)
    watch(() => route.path, closeDrawer)

    watch(drawerOpen, (open) => {
      document.body.style.overflow = open ? 'hidden' : ''
    })

    onMounted(() => {
      loadTasks()
      document.addEventListener('keydown', handleKeydown)
      drawerQuery.addEventListener('change', handleBreakpoint)
    })

    onUnmounted(() => {
      document.removeEventListener('keydown', handleKeydown)
      drawerQuery.removeEventListener('change', handleBreakpoint)
    })

    return {
      t,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask,
      isDrawer,
      collapsed,
      drawerOpen,
      sidebar,
      topbar,
      toggleCollapse,
      openDrawer,
      closeDrawer
    }
  }
}
</script>

<style>
:root {
  /* Surfaces */
  --bg-app: #f8fafc;
  --bg-surface: #ffffff;
  --bg-sidebar: #0f172a;
  --bg-sidebar-hover: #1e293b;
  --bg-sidebar-active: #1e3a5f;

  /* Text */
  --text-primary: #0f172a;
  --text-secondary: #64748b;
  --text-on-dark: #e2e8f0;
  --text-on-dark-muted: #94a3b8;

  /* Borders */
  --border: #e2e8f0;

  /* Accent and status */
  --accent: #2563eb;
  --success: #16a34a;
  --warning: #ca8a04;
  --danger: #dc2626;

  /* Spacing scale (4px base) */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-5: 1.5rem;
  --space-6: 2rem;

  /* Radius, elevation, layout */
  --radius-sm: 6px;
  --radius-md: 10px;
  --shadow-card: 0 1px 2px rgba(15, 23, 42, 0.04), 0 1px 3px rgba(15, 23, 42, 0.06);
  --sidebar-width: 248px;
  --sidebar-width-collapsed: 72px;
  --topbar-height: 56px;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background: var(--bg-app);
  color: var(--text-primary);
  font-size: 0.875rem;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.app-shell {
  display: flex;
  min-height: 100vh;
}

/* min-width: 0 lets wide tables scroll inside their container instead of stretching the page */
.app-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.drawer-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.5);
  z-index: 150;
}

.main-content {
  flex: 1;
  max-width: 1440px;
  width: 100%;
  margin: 0 auto;
  padding: var(--space-5) var(--space-6);
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-4);
  margin-bottom: var(--space-5);
}

.page-header h1 {
  font-size: 1.5rem;
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: -0.025em;
}

.page-header p {
  margin-top: var(--space-1);
  color: var(--text-secondary);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-5);
}

/* Two card variants only: .card (sections) and .stat-card (dense metrics) */
.card,
.stat-card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-card);
  min-width: 0;
}

.card {
  padding: var(--space-5);
  margin-bottom: var(--space-4);
}

.stat-card {
  padding: var(--space-4);
  /* Lets the value size itself to the card, so long amounts stay on one line */
  container-type: inline-size;
}

.stat-label {
  color: var(--text-secondary);
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: clamp(1.25rem, 12cqi, 1.75rem);
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.025em;
  overflow-wrap: anywhere;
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
  color: var(--accent);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--border);
}

.card-title {
  font-size: 1rem;
  font-weight: 600;
  color: var(--text-primary);
}

.table-container {
  overflow-x: auto;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--bg-app);
  border-bottom: 1px solid var(--border);
}

th {
  text-align: left;
  padding: var(--space-3);
  font-weight: 600;
  color: var(--text-secondary);
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

td {
  padding: var(--space-3);
  border-top: 1px solid #f1f5f9;
  color: #334155;
  font-size: 0.875rem;
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--bg-app);
}

.badge {
  display: inline-block;
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-sm);
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  white-space: nowrap;
}

/* Every badge modifier maps to one of the four status colors */
.badge.success,
.badge.increasing {
  background: #dcfce7;
  color: #166534;
}

.badge.warning,
.badge.medium {
  background: #fef9c3;
  color: #854d0e;
}

.badge.danger,
.badge.decreasing,
.badge.high {
  background: #fee2e2;
  color: #991b1b;
}

.badge.info,
.badge.stable,
.badge.low {
  background: #dbeafe;
  color: #1e40af;
}

.loading {
  text-align: center;
  padding: var(--space-6);
  color: var(--text-secondary);
}

.error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  padding: var(--space-4);
  border-radius: var(--radius-sm);
  margin: var(--space-4) 0;
}

@media (max-width: 1280px) {
  .main-content {
    padding: var(--space-4) var(--space-5);
  }
}

@media (max-width: 768px) {
  .main-content {
    padding: var(--space-4);
  }

  .card {
    padding: var(--space-4);
  }

  .stats-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  /* Keep headers on one line so tables scroll sideways rather than squashing */
  th {
    white-space: nowrap;
  }
}
</style>
