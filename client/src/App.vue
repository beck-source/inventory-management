<template>
  <div class="app-shell" :class="{ rail: isRail }">
    <!-- Slim top bar: only rendered below 1024px, hosts the drawer toggle -->
    <header class="topbar">
      <button
        class="menu-btn"
        type="button"
        aria-label="Open navigation"
        :aria-expanded="sidebarOpen"
        @click="sidebarOpen = true"
      >
        <svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round">
          <path d="M3 5h14M3 10h14M3 15h14" />
        </svg>
      </button>
      <span class="topbar-title">{{ t('nav.companyName') }}</span>
    </header>

    <!-- Backdrop closes the drawer on tap -->
    <div v-if="sidebarOpen" class="sidebar-backdrop" @click="sidebarOpen = false"></div>

    <aside class="sidebar" :class="{ open: sidebarOpen }">
      <div class="sidebar-brand">
        <span class="brand-mark">
          <svg viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round">
            <path d="M10 2l7 4v8l-7 4-7-4V6l7-4z" />
            <path d="M3 6l7 4 7-4M10 10v8" />
          </svg>
        </span>
        <div class="brand-text">
          <span class="brand-name">{{ t('nav.companyName') }}</span>
          <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
        </div>
        <button class="drawer-close" type="button" aria-label="Close navigation" @click="sidebarOpen = false">
          <svg viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round">
            <path d="M5 5l10 10M15 5L5 15" />
          </svg>
        </button>
      </div>

      <nav class="sidebar-nav">
        <router-link to="/" :class="{ active: $route.path === '/' }" :title="t('nav.overview')">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"><rect x="3" y="3" width="6" height="6" rx="1" /><rect x="11" y="3" width="6" height="6" rx="1" /><rect x="3" y="11" width="6" height="6" rx="1" /><rect x="11" y="11" width="6" height="6" rx="1" /></svg>
          <span class="nav-label">{{ t('nav.overview') }}</span>
        </router-link>
        <router-link to="/inventory" :class="{ active: $route.path === '/inventory' }" :title="t('nav.inventory')">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"><path d="M10 2l7 4v8l-7 4-7-4V6l7-4z" /><path d="M3 6l7 4 7-4M10 10v8" /></svg>
          <span class="nav-label">{{ t('nav.inventory') }}</span>
        </router-link>
        <router-link to="/orders" :class="{ active: $route.path === '/orders' }" :title="t('nav.orders')">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="3" width="12" height="14" rx="2" /><path d="M7 7h6M7 10h6M7 13h3" /></svg>
          <span class="nav-label">{{ t('nav.orders') }}</span>
        </router-link>
        <router-link to="/spending" :class="{ active: $route.path === '/spending' }" :title="t('nav.finance')">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="10" cy="10" r="7" /><path d="M12 7.5c-.4-.6-1.1-1-2-1-1.1 0-2 .6-2 1.5s.9 1.3 2 1.5 2 .6 2 1.5-.9 1.5-2 1.5c-.9 0-1.6-.4-2-1M10 5v1.5M10 13.5V15" /></svg>
          <span class="nav-label">{{ t('nav.finance') }}</span>
        </router-link>
        <router-link to="/demand" :class="{ active: $route.path === '/demand' }" :title="t('nav.demandForecast')">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 15l5-5 3 3 6-7" /><path d="M13 6h4v4" /></svg>
          <span class="nav-label">{{ t('nav.demandForecast') }}</span>
        </router-link>
        <router-link to="/reports" :class="{ active: $route.path === '/reports' }" :title="'Reports'">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M6 2h5l5 5v10a1 1 0 01-1 1H6a1 1 0 01-1-1V3a1 1 0 011-1z" /><path d="M11 2v5h5M8 11h5M8 14h5" /></svg>
          <span class="nav-label">Reports</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <!-- Collapse toggle: only shown at >= 768px (the drawer is used below that) -->
        <button
          class="rail-toggle"
          type="button"
          :aria-label="isRail ? 'Expand sidebar' : 'Collapse sidebar'"
          :aria-expanded="!isRail"
          :title="isRail ? 'Expand sidebar' : 'Collapse sidebar'"
          @click="toggleRail"
        >
          <svg viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" :class="{ flipped: isRail }">
            <path d="M12 5l-5 5 5 5" />
          </svg>
          <span class="nav-label">Collapse</span>
        </button>
        <LanguageSwitcher />
        <ProfileMenu
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </div>
    </aside>

    <div class="app-main">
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
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    // Mobile drawer open state (local UI only); closes whenever the route changes
    const sidebarOpen = ref(false)
    const route = useRoute()

    // Rail (icons-only) state. `collapsed` is the user's explicit choice:
    // null = no choice yet (follow the breakpoint), true = rail, false = full.
    // It is persisted in localStorage. The breakpoint default exists so tablets
    // get a rail without anyone clicking; an explicit choice always wins.
    const STORAGE_KEY = 'sidebar-collapsed'
    const readPref = () => {
      try {
        const v = localStorage.getItem(STORAGE_KEY)
        return v === 'true' ? true : v === 'false' ? false : null
      } catch (e) { return null }
    }
    const collapsed = ref(readPref())
    // 768-1023px: rail by default (the CSS only applies .rail at >= 768px)
    const midMq = window.matchMedia('(min-width: 768px) and (max-width: 1023px)')
    const isMid = ref(midMq.matches)
    const onMidChange = (e) => { isMid.value = e.matches }
    midMq.addEventListener('change', onMidChange)
    onBeforeUnmount(() => midMq.removeEventListener('change', onMidChange))
    const isRail = computed(() => collapsed.value === null ? isMid.value : collapsed.value)
    const toggleRail = () => {
      collapsed.value = !isRail.value
      try { localStorage.setItem(STORAGE_KEY, String(collapsed.value)) } catch (e) { /* storage unavailable */ }
    }
    watch(() => route.path, () => { sidebarOpen.value = false })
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
      showProfileDetails,
      showTasks,
      sidebarOpen,
      isRail,
      toggleRail,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: var(--font-sans);
  font-size: var(--text-base);
  background: var(--color-bg);
  color: var(--color-text);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.app-shell {
  min-height: 100vh;
  /* Current sidebar width; sidebar and main margin both follow it. Phones
     ignore it (drawer is always full width, main has no margin). */
  --sb-w: var(--sidebar-width);
}

.rail-toggle { display: none; }


/* ---------- Sidebar ---------- */
.sidebar {
  position: fixed;
  top: 0;
  left: 0;
  bottom: 0;
  width: var(--sb-w);
  transition: width var(--transition-fast);
  display: flex;
  flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  z-index: var(--z-sidebar);
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: var(--topbar-height);
  padding: 0 var(--space-5);
  flex-shrink: 0;
}

.brand-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: var(--radius-md);
  background: var(--color-accent);
  color: #fff;
  flex-shrink: 0;
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
}

.brand-name {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-subtitle {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-nav {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-4) var(--space-3);
}

.sidebar-nav a {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-text-muted);
  font-size: var(--text-sm);
  font-weight: 500;
  text-decoration: none;
  transition: background var(--transition-fast), color var(--transition-fast);
}

.sidebar-nav a svg {
  width: 18px;
  height: 18px;
  flex-shrink: 0;
}

.sidebar-nav a:hover {
  background: var(--color-bg);
  color: var(--color-text);
}

.sidebar-nav a.active {
  background: var(--color-accent-tint);
  color: var(--color-accent);
}

/* Footer is not overflow-hidden so the language/profile dropdowns can open upward */
.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-4);
  border-top: 1px solid var(--color-border);
  flex-shrink: 0;
}

.menu-btn,
.drawer-close {
  display: none;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  color: var(--color-text-muted);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.menu-btn:hover,
.drawer-close:hover {
  background: var(--color-bg);
}

.topbar,
.sidebar-backdrop {
  display: none;
}

/* ---------- Main area ---------- */
.app-main {
  margin-left: var(--sb-w);
  transition: margin-left var(--transition-fast);
  min-width: 0;
  /* Filter bar sticks to the very top on desktop (no top bar there) */
  --filters-top: 0px;
}

.main-content {
  max-width: var(--content-max-width);
  margin: 0 auto;
  padding: var(--space-6) var(--space-8) var(--space-12);
}

/* Below 768px (phones) the sidebar becomes an off-canvas drawer */
@media (max-width: 767px) {
  .topbar {
    position: sticky;
    top: 0;
    display: flex;
    align-items: center;
    gap: var(--space-3);
    height: var(--topbar-height);
    padding: 0 var(--space-4);
    background: var(--color-surface);
    border-bottom: 1px solid var(--color-border);
    /* Above sticky filters (z 25) but below drawer/backdrop */
    z-index: var(--z-topbar);
  }

  .topbar-title {
    font-size: var(--text-sm);
    font-weight: 600;
  }

  .menu-btn,
  .drawer-close {
    display: inline-flex;
  }

  .drawer-close {
    border: none;
  }

  .sidebar {
    width: var(--sidebar-width);
    transform: translateX(-100%);
    transition: transform 180ms ease;
    z-index: calc(var(--z-drawer) + 1); /* drawer panel above its own backdrop */
    box-shadow: none;
  }

  /* .open is toggled by the single sidebarOpen ref in App.vue */
  .sidebar.open {
    transform: translateX(0);
    box-shadow: var(--shadow-lg);
  }

  .sidebar-backdrop {
    display: block;
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.5);
    z-index: var(--z-drawer);
  }

  .app-main {
    margin-left: 0;
    /* Filter bar is not sticky on phones (it wraps to several rows) */
    --filters-top: auto;
  }

  .main-content {
    padding: var(--space-4) var(--space-4) var(--space-8);
  }
}

/* ---------- Rail (icons-only) mode, >= 768px ---------- */
.rail-toggle {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 36px;
  padding: 0 var(--space-3);
  border: none;
  border-radius: var(--radius-md);
  background: none;
  color: var(--color-text-muted);
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: 500;
  cursor: pointer;
  transition: background var(--transition-fast), color var(--transition-fast);
}
.rail-toggle:hover { background: var(--color-bg); color: var(--color-text); }
.rail-toggle svg { flex-shrink: 0; transition: transform var(--transition-fast); }
.rail-toggle svg.flipped { transform: rotate(180deg); }

@media (max-width: 767px) {
  .rail-toggle { display: none; }
}

@media (min-width: 768px) {
  .app-shell.rail { --sb-w: var(--sidebar-width-collapsed); }

  .rail .brand-text,
  .rail .drawer-close,
  .rail .nav-label { display: none; }

  .rail .sidebar-brand { justify-content: center; padding: 0; }
  .rail .sidebar-nav { padding: var(--space-4) var(--space-2); }
  .rail .sidebar-nav a,
  .rail .rail-toggle { justify-content: center; padding: 0; }

  /* Compact footer controls: icon/avatar only */
  .rail .sidebar-footer { padding: var(--space-3) var(--space-2); align-items: center; }
  .rail .sidebar .language-label,
  .rail .sidebar .language-button .chevron,
  .rail .sidebar .profile-name,
  .rail .sidebar .profile-button .chevron { display: none; }
  .rail .sidebar .language-switcher,
  .rail .sidebar .profile-menu { width: 100%; }
  .rail .sidebar .language-button,
  .rail .sidebar .profile-button { justify-content: center; padding: 0; width: 100%; height: 40px; }

  /* The sidebar has no overflow clipping on the footer, so menus open to the
     right of the rail, over the page content (they live in the sidebar's
     z-index 20 context; modals at 100 still cover them). */
  .rail .sidebar .dropdown-menu {
    bottom: 0;
    left: calc(100% + var(--space-2));
    right: auto;
    width: 240px;
    min-width: 0;
  }
}

/* Users who prefer reduced motion get instant width/margin changes */
@media (prefers-reduced-motion: reduce) {
  .sidebar, .app-main, .rail-toggle svg { transition: none; }
}

/* ---------- Shared page primitives (used by views) ---------- */
.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: var(--text-xl);
  font-weight: 600;
  color: var(--color-text);
  margin-bottom: var(--space-1);
  letter-spacing: -0.02em;
}

.page-header p {
  color: var(--color-text-muted);
  font-size: var(--text-sm);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}

.stat-card {
  background: var(--color-surface);
  padding: var(--space-5);
  border-radius: var(--radius-lg);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  transition: border-color var(--transition-fast), box-shadow var(--transition-fast);
}

.stat-card:hover {
  border-color: var(--color-border-strong);
  box-shadow: var(--shadow-md);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: var(--text-sm);
  font-weight: 500;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: var(--text-2xl);
  font-weight: 600;
  color: var(--color-text);
  letter-spacing: -0.02em;
}

.stat-card.warning .stat-value { color: var(--color-warning); }
.stat-card.success .stat-value { color: var(--color-success); }
.stat-card.danger .stat-value { color: var(--color-danger); }
.stat-card.info .stat-value { color: var(--color-info); }

.card {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  padding: var(--space-5);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  margin-bottom: var(--space-6);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2) var(--space-4);
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: var(--text-lg);
  font-weight: 600;
  color: var(--color-text);
  letter-spacing: -0.01em;
}

/* Wide tables scroll inside the card, never the page */
.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-bg);
}

th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-weight: 600;
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  white-space: nowrap;
}

td {
  padding: var(--space-3) var(--space-4);
  border-top: 1px solid var(--color-border);
  color: var(--color-text);
  font-size: var(--text-sm);
}

tbody tr {
  transition: background-color var(--transition-fast);
}

tbody tr:hover {
  background: var(--color-bg);
}

.badge {
  display: inline-flex;
  align-items: center;
  padding: 2px var(--space-2);
  border-radius: var(--radius-full);
  font-size: var(--text-xs);
  font-weight: 500;
  white-space: nowrap;
}

.badge.success,
.badge.increasing { background: var(--color-success-tint); color: var(--color-success); }
.badge.warning,
.badge.medium { background: var(--color-warning-tint); color: var(--color-warning); }
.badge.danger,
.badge.decreasing,
.badge.high { background: var(--color-danger-tint); color: var(--color-danger); }
.badge.info,
.badge.low { background: var(--color-info-tint); color: var(--color-info); }
.badge.stable { background: var(--color-accent-tint); color: var(--color-accent); }

.loading {
  text-align: center;
  padding: var(--space-12);
  color: var(--color-text-muted);
  font-size: var(--text-sm);
}

.error {
  background: var(--color-danger-tint);
  border: 1px solid #fecaca;
  color: var(--color-danger);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
  font-size: var(--text-sm);
}
</style>
