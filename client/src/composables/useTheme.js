import { ref, watch } from 'vue'

const STORAGE_KEY = 'app-theme'

// Resolve the initial theme: saved choice wins, otherwise follow the OS preference.
// localStorage / matchMedia can throw or be missing (private mode, SSR), so guard both.
const getInitialTheme = () => {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved === 'light' || saved === 'dark') return saved
  } catch (err) {
    // ignore: fall through to system preference
  }
  const prefersDark = typeof window !== 'undefined' &&
    window.matchMedia &&
    window.matchMedia('(prefers-color-scheme: dark)').matches
  return prefersDark ? 'dark' : 'light'
}

// Module-level state so every component shares the same theme (same pattern as useI18n)
const theme = ref(getInitialTheme())

// The data-theme attribute on <html> drives the CSS custom properties in App.vue
const applyTheme = (value) => {
  document.documentElement.setAttribute('data-theme', value)
}

applyTheme(theme.value)

watch(theme, (value) => {
  applyTheme(value)
  try {
    localStorage.setItem(STORAGE_KEY, value)
  } catch (err) {
    // storage unavailable: theme still works for this session
  }
})

export function useTheme() {
  const toggleTheme = () => {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
  }

  return { theme, toggleTheme }
}
