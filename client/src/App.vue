<template>
  <div class="app">
    <header class="top-nav">
      <div class="nav-container">
        <div class="logo">
          <h1>{{ t('nav.companyName') }}</h1>
          <span class="subtitle">{{ t('nav.subtitle') }}</span>
        </div>
        <nav class="nav-tabs">
          <router-link to="/" :class="{ active: $route.path === '/' }">
            {{ t('nav.overview') }}
          </router-link>
          <router-link to="/inventory" :class="{ active: $route.path === '/inventory' }">
            {{ t('nav.inventory') }}
          </router-link>
          <router-link to="/orders" :class="{ active: $route.path === '/orders' }">
            {{ t('nav.orders') }}
          </router-link>
          <router-link to="/spending" :class="{ active: $route.path === '/spending' }">
            {{ t('nav.finance') }}
          </router-link>
          <router-link to="/demand" :class="{ active: $route.path === '/demand' }">
            {{ t('nav.demandForecast') }}
          </router-link>
          <router-link to="/restocking" :class="{ active: $route.path === '/restocking' }">
            {{ t('nav.restocking') }}
          </router-link>
          <router-link to="/reports" :class="{ active: $route.path === '/reports' }">
            {{ t('nav.reports') }}
          </router-link>
        </nav>
        <LanguageSwitcher />
        <ThemeToggle />
        <ProfileMenu
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </div>
    </header>
    <FilterBar />
    <main class="main-content">
      <router-view />
    </main>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      :error="tasksError"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, computed } from 'vue'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'
import ThemeToggle from './components/ThemeToggle.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher,
    ThemeToggle
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])
    // Translated error shown inside TasksModal; cleared at the start of every task action
    const tasksError = ref('')

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      tasksError.value = ''
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        tasksError.value = t('tasks.loadError')
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      tasksError.value = ''
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        tasksError.value = t('tasks.addError')
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      tasksError.value = ''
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
        tasksError.value = t('tasks.deleteError')
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      tasksError.value = ''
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
        tasksError.value = t('tasks.toggleError')
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    return {
      t,
      showProfileDetails,
      showTasks,
      tasks,
      tasksError,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
/*
 * Theme tokens.
 * :root holds the light theme (identical to the original hardcoded colors).
 * [data-theme="dark"] on <html> overrides them; it is set by useTheme.js
 * (and early by the inline script in index.html to avoid a flash).
 * Status groups come in fg / bg (strong tint) / bg-alt / bg-soft (lightest tint) / border variants.
 * Brand accents (#3b82f6, #10b981, #ef4444, #f59e0b, #8b5cf6) are readable on both themes and stay literal.
 */
:root {
  color-scheme: light;

  /* Surfaces */
  --bg-page: #f8fafc;
  --bg-surface: #ffffff;       /* cards, modals, dropdowns */
  --bg-subtle: #f8fafc;        /* table header, row hover, quiet panels */
  --bg-elevated: #f1f5f9;      /* hover fills, chips, secondary buttons */
  --bg-track: #e2e8f0;         /* progress / donut tracks, strong fills */
  --bg-header: #ffffff;        /* top navigation */
  --bg-input: #ffffff;         /* inputs, selects, textareas */
  --bg-inverse: #0f172a;       /* dark primary buttons / bars */
  --bg-inverse-hover: #1e293b;
  --text-inverse: #ffffff;     /* text on --bg-inverse */
  --overlay: rgba(0, 0, 0, 0.5); /* modal backdrop */

  /* Borders */
  --border: #e2e8f0;
  --border-strong: #cbd5e1;
  --border-subtle: #f1f5f9;    /* row dividers */

  /* Text */
  --text-base: #1e293b;        /* default body text */
  --text-primary: #0f172a;
  --text-body: #334155;
  --text-secondary: #475569;
  --text-muted: #64748b;
  --text-faint: #94a3b8;

  /* Accent (blue) / info */
  --accent: #2563eb;
  --info-fg: #1e40af;
  --info-bg: #dbeafe;
  --info-bg-soft: #eff6ff;
  --info-border: #bfdbfe;
  --info-border-alt: #93c5fd;

  /* Success (green) */
  --success-fg: #065f46;
  --success-strong: #059669;
  --success-deep: #166534;
  --success-mid: #16a34a;
  --success-bg: #d1fae5;
  --success-bg-alt: #dcfce7;
  --success-bg-soft: #f0fdf4;
  --success-border: #a7f3d0;
  --success-border-alt: #bbf7d0;
  --success-border-alt2: #86efac;

  /* Warning (amber / orange) */
  --warning-fg: #92400e;
  --warning-strong: #ea580c;
  --warning-bg: #fed7aa;
  --warning-bg-alt: #fef3c7;
  --warning-bg-soft: #fffbeb;
  --warning-border: #fed7aa;
  --warning-border-alt: #fcd34d;

  /* Danger (red) */
  --danger-fg: #991b1b;
  --danger-strong: #dc2626;
  --danger-deep: #b91c1c;
  --danger-bg: #fecaca;
  --danger-bg-alt: #fee2e2;
  --danger-bg-soft: #fef2f2;
  --danger-border: #fecaca;

  /* Purple (stable trend) */
  --purple-fg: #3730a3;
  --purple-bg: #e0e7ff;
  --purple-bg-soft: #f5f3ff;
  --purple-border: #c4b5fd;
}

[data-theme="dark"] {
  /* Makes native controls (select popups, scrollbars, date pickers) render dark */
  color-scheme: dark;

  --bg-page: #0b1220;
  --bg-surface: #111a2c;
  --bg-subtle: #162036;
  --bg-elevated: #1c2740;
  --bg-track: #2a3652;
  --bg-header: #0f1729;
  --bg-input: #0d1526;
  --bg-inverse: #e2e8f0;
  --bg-inverse-hover: #f8fafc;
  --text-inverse: #0f172a;
  --overlay: rgba(0, 0, 0, 0.7);

  --border: #263248;
  --border-strong: #3a4a68;
  --border-subtle: #1b2640;

  --text-base: #e2e8f0;
  --text-primary: #f1f5f9;
  --text-body: #cbd5e1;
  --text-secondary: #b4c0d2;
  --text-muted: #94a3b8;
  --text-faint: #7b8aa3;

  /* Dark status colors: translucent tints of the brand hue + light foregrounds */
  --accent: #60a5fa;
  --info-fg: #93c5fd;
  --info-bg: rgba(59, 130, 246, 0.22);
  --info-bg-soft: rgba(59, 130, 246, 0.12);
  --info-border: rgba(96, 165, 250, 0.4);
  --info-border-alt: rgba(96, 165, 250, 0.5);

  --success-fg: #6ee7b7;
  --success-strong: #34d399;
  --success-deep: #86efac;
  --success-mid: #4ade80;
  --success-bg: rgba(16, 185, 129, 0.2);
  --success-bg-alt: rgba(16, 185, 129, 0.16);
  --success-bg-soft: rgba(16, 185, 129, 0.1);
  --success-border: rgba(52, 211, 153, 0.4);
  --success-border-alt: rgba(52, 211, 153, 0.4);
  --success-border-alt2: rgba(52, 211, 153, 0.5);

  --warning-fg: #fcd34d;
  --warning-strong: #fb923c;
  --warning-bg: rgba(245, 158, 11, 0.2);
  --warning-bg-alt: rgba(245, 158, 11, 0.16);
  --warning-bg-soft: rgba(245, 158, 11, 0.1);
  --warning-border: rgba(245, 158, 11, 0.4);
  --warning-border-alt: rgba(245, 158, 11, 0.5);

  --danger-fg: #fca5a5;
  --danger-strong: #f87171;
  --danger-deep: #fca5a5;
  --danger-bg: rgba(239, 68, 68, 0.22);
  --danger-bg-alt: rgba(239, 68, 68, 0.16);
  --danger-bg-soft: rgba(239, 68, 68, 0.1);
  --danger-border: rgba(248, 113, 113, 0.4);

  --purple-fg: #c4b5fd;
  --purple-bg: rgba(139, 92, 246, 0.22);
  --purple-bg-soft: rgba(139, 92, 246, 0.12);
  --purple-border: rgba(167, 139, 250, 0.45);
}

/* Form controls without their own background pick up the themed input colors */
input,
select,
textarea {
  background-color: var(--bg-input);
  color: var(--text-primary);
}
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background: var(--bg-page);
  color: var(--text-base);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.top-nav {
  background: var(--bg-header);
  border-bottom: 1px solid var(--border);
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);
  position: sticky;
  top: 0;
  z-index: 100;
}

.nav-container {
  max-width: 1600px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  padding: 0 2rem;
  height: 70px;
}

.nav-container > .nav-tabs {
  margin-left: auto;
  margin-right: 1rem;
}

.nav-container > .language-switcher,
.nav-container > .theme-toggle {
  margin-right: 1rem;
}

.logo {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
}

.logo h1 {
  font-size: 1.375rem;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.025em;
}

.subtitle {
  font-size: 0.813rem;
  color: var(--text-muted);
  font-weight: 400;
  padding-left: 0.75rem;
  border-left: 1px solid var(--border);
}

.nav-tabs {
  display: flex;
  gap: 0.25rem;
}

.nav-tabs a {
  padding: 0.625rem 1.25rem;
  color: var(--text-muted);
  text-decoration: none;
  font-weight: 500;
  font-size: 0.938rem;
  border-radius: 6px;
  transition: all 0.2s ease;
  position: relative;
}

.nav-tabs a:hover {
  color: var(--text-primary);
  background: var(--bg-elevated);
}

.nav-tabs a.active {
  color: var(--accent);
  background: var(--info-bg-soft);
}

.nav-tabs a.active::after {
  content: '';
  position: absolute;
  bottom: -1px;
  left: 0;
  right: 0;
  height: 2px;
  background: #2563eb;
}

.main-content {
  flex: 1;
  max-width: 1600px;
  width: 100%;
  margin: 0 auto;
  padding: 1.5rem 2rem;
}

.page-header {
  margin-bottom: 1.5rem;
}

.page-header h2 {
  font-size: 1.875rem;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 0.375rem;
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--text-muted);
  font-size: 0.938rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 1.25rem;
  margin-bottom: 1.5rem;
}

.stat-card {
  background: var(--bg-surface);
  padding: 1.25rem;
  border-radius: 10px;
  border: 1px solid var(--border);
  transition: all 0.2s ease;
}

.stat-card:hover {
  border-color: var(--border-strong);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
}

.stat-label {
  color: var(--text-muted);
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 0.625rem;
}

.stat-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.025em;
}

.stat-card.warning .stat-value {
  color: var(--warning-strong);
}

.stat-card.success .stat-value {
  color: var(--success-strong);
}

.stat-card.danger .stat-value {
  color: var(--danger-strong);
}

.stat-card.info .stat-value {
  color: var(--accent);
}

.card {
  background: var(--bg-surface);
  border-radius: 10px;
  padding: 1.25rem;
  border: 1px solid var(--border);
  margin-bottom: 1.25rem;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  padding-bottom: 0.875rem;
  border-bottom: 1px solid var(--border);
}

.card-title {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--text-primary);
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
  background: var(--bg-subtle);
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}

th {
  text-align: left;
  padding: 0.5rem 0.75rem;
  font-weight: 600;
  color: var(--text-secondary);
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: 0.5rem 0.75rem;
  border-top: 1px solid var(--border-subtle);
  color: var(--text-body);
  font-size: 0.875rem;
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--bg-subtle);
}

.badge {
  display: inline-block;
  padding: 0.313rem 0.75rem;
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success {
  background: var(--success-bg);
  color: var(--success-fg);
}

.badge.warning {
  background: var(--warning-bg);
  color: var(--warning-fg);
}

.badge.danger {
  background: var(--danger-bg);
  color: var(--danger-fg);
}

.badge.info {
  background: var(--info-bg);
  color: var(--info-fg);
}

.badge.increasing {
  background: var(--success-bg);
  color: var(--success-fg);
}

.badge.decreasing {
  background: var(--danger-bg);
  color: var(--danger-fg);
}

.badge.stable {
  background: var(--purple-bg);
  color: var(--purple-fg);
}

.badge.high {
  background: var(--danger-bg);
  color: var(--danger-fg);
}

.badge.medium {
  background: var(--warning-bg);
  color: var(--warning-fg);
}

.badge.low {
  background: var(--info-bg);
  color: var(--info-fg);
}

.loading {
  text-align: center;
  padding: 3rem;
  color: var(--text-muted);
  font-size: 0.938rem;
}

.retry-btn {
  margin-left: 0.75rem;
  padding: 0.25rem 0.75rem;
  background: var(--bg-surface);
  color: var(--danger-fg);
  border: 1px solid var(--danger-fg);
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
}

.retry-btn:hover {
  background: var(--danger-bg-soft);
}

.error {
  background: var(--danger-bg-soft);
  border: 1px solid var(--danger-border);
  color: var(--danger-fg);
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
  font-size: 0.938rem;
}
</style>
