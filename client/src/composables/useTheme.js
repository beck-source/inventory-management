import { ref, watch } from 'vue'

const KEY = 'theme'

// Saved choice wins; otherwise follow the OS preference.
const stored = localStorage.getItem(KEY)
const theme = ref(
  stored === 'dark' || stored === 'light'
    ? stored
    : (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')
)

// Set the attribute at module load (not only in the watcher) so the first paint
// already uses the right theme and there is no light flash.
document.documentElement.dataset.theme = theme.value

watch(theme, (v) => {
  document.documentElement.dataset.theme = v
  localStorage.setItem(KEY, v)
})

export function useTheme() {
  const toggleTheme = () => {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
  }
  return { theme, toggleTheme }
}
