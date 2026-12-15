import { ref, watch, onMounted, onBeforeUnmount } from 'vue'

const KEY = 'sidebar-collapsed'
const MOBILE_QUERY = '(max-width: 767px)'

// Module-level refs so every component shares one sidebar state.
const collapsed = ref(localStorage.getItem(KEY) === '1')
const drawerOpen = ref(false)
const mq = window.matchMedia(MOBILE_QUERY)
const isMobile = ref(mq.matches)

watch(collapsed, (v) => localStorage.setItem(KEY, v ? '1' : '0'))

// Keep isMobile in sync; leaving mobile width must also dismiss the drawer.
mq.addEventListener('change', (e) => {
  isMobile.value = e.matches
  if (!e.matches) drawerOpen.value = false
})

export function useSidebar() {
  const onKey = (e) => {
    if (e.key === 'Escape') drawerOpen.value = false
  }
  onMounted(() => window.addEventListener('keydown', onKey))
  onBeforeUnmount(() => window.removeEventListener('keydown', onKey))

  return {
    collapsed,
    drawerOpen,
    isMobile,
    toggleCollapsed: () => { collapsed.value = !collapsed.value },
    openDrawer: () => { drawerOpen.value = true },
    closeDrawer: () => { drawerOpen.value = false }
  }
}
