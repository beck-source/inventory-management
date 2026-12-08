import { ref, computed } from "vue";

const STORAGE_KEY = "app-theme";

// localStorage can throw (privacy mode, blocked storage), so every access is guarded
const readSaved = () => {
  try {
    const value = localStorage.getItem(STORAGE_KEY);
    return value === "dark" || value === "light" ? value : null;
  } catch (e) {
    return null;
  }
};

// First visit (nothing saved): follow the OS preference
const systemPrefersDark = () => {
  try {
    return window.matchMedia("(prefers-color-scheme: dark)").matches;
  } catch (e) {
    return false;
  }
};

const applyTheme = (theme) => {
  document.documentElement.setAttribute("data-theme", theme);
};

// Module-level shared state, resolved and applied at import time (before the app mounts)
// so the first paint already uses the right theme. index.html also sets it earlier via an inline script.
const currentTheme = ref(
  readSaved() || (systemPrefersDark() ? "dark" : "light"),
);
applyTheme(currentTheme.value);

export function useTheme() {
  const toggleTheme = () => {
    currentTheme.value = currentTheme.value === "dark" ? "light" : "dark";
    applyTheme(currentTheme.value);
    try {
      localStorage.setItem(STORAGE_KEY, currentTheme.value);
    } catch (e) {
      // Storage unavailable: theme still applies for this session
    }
  };

  return {
    theme: computed(() => currentTheme.value),
    isDark: computed(() => currentTheme.value === "dark"),
    toggleTheme,
  };
}
