import { ref, computed } from 'vue'

const manualCollapsed = ref(localStorage.getItem('sidebar-collapsed') === 'true')
const windowWidth = ref(window.innerWidth)

// Single module-level listener so multiple useSidebar() calls don't stack handlers
window.addEventListener('resize', () => {
  windowWidth.value = window.innerWidth
})

const SMALL_SCREEN = 1024

// Small screens: the sidebar starts icons-only. Tapping the toggle opens it as an overlay
// (the content does not move). This flag is not saved, so small screens always start icons-only.
const mobileExpanded = ref(false)

export function useSidebar() {
  const isSmallScreen = computed(() => windowWidth.value < SMALL_SCREEN)

  // Icons-only state. Small screens use mobileExpanded; desktop uses the saved preference.
  const collapsed = computed(() =>
    isSmallScreen.value ? !mobileExpanded.value : manualCollapsed.value
  )

  const toggle = () => {
    if (isSmallScreen.value) {
      mobileExpanded.value = !mobileExpanded.value
      return
    }
    manualCollapsed.value = !manualCollapsed.value
    localStorage.setItem('sidebar-collapsed', String(manualCollapsed.value))
  }

  // Called when a nav link is tapped. On small screens, close the overlay so the page is visible.
  const closeOnSmallScreen = () => {
    if (isSmallScreen.value) mobileExpanded.value = false
  }

  return { collapsed, toggle, isSmallScreen, closeOnSmallScreen }
}
