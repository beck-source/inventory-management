<template>
  <div class="language-switcher">
    <button
      class="language-button"
      :aria-label="localeName"
      @click="toggleDropdown"
      @blur="handleBlur"
    >
      <svg
        width="20"
        height="20"
        viewBox="0 0 20 20"
        fill="none"
        class="globe-icon"
      >
        <circle cx="10" cy="10" r="7.5" stroke="currentColor" stroke-width="1.5"/>
        <path d="M3 10H17" stroke="currentColor" stroke-width="1.5"/>
        <path d="M10 3C10 3 7.5 5.5 7.5 10C7.5 14.5 10 17 10 17" stroke="currentColor" stroke-width="1.5"/>
        <path d="M10 3C10 3 12.5 5.5 12.5 10C12.5 14.5 10 17 10 17" stroke="currentColor" stroke-width="1.5"/>
      </svg>
      <span class="language-label">{{ localeName }}</span>
      <svg
        class="chevron"
        :class="{ 'chevron-open': isDropdownOpen }"
        width="16"
        height="16"
        viewBox="0 0 16 16"
        fill="none"
      >
        <path d="M4 6L8 10L12 6" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
      </svg>
    </button>

    <div v-if="isDropdownOpen" class="dropdown-menu">
      <button
        v-for="locale in availableLocales"
        :key="locale"
        class="dropdown-item"
        :class="{ active: currentLocale === locale }"
        @mousedown.prevent="selectLanguage(locale)"
      >
        <span class="language-name">{{ getLanguageName(locale) }}</span>
        <svg
          v-if="currentLocale === locale"
          width="18"
          height="18"
          viewBox="0 0 18 18"
          fill="none"
          class="check-icon"
        >
          <path d="M4 9L7.5 12.5L14 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useI18n } from '../composables/useI18n'

const { currentLocale, setLocale, availableLocales, localeName } = useI18n()

const isDropdownOpen = ref(false)

const languageNames = {
  en: 'English',
  ja: '日本語'
}

const getLanguageName = (locale) => {
  return languageNames[locale] || locale
}

const toggleDropdown = () => {
  isDropdownOpen.value = !isDropdownOpen.value
}

const handleBlur = () => {
  // Delay to allow mousedown events on dropdown items to fire first
  setTimeout(() => {
    isDropdownOpen.value = false
  }, 200)
}

const selectLanguage = (locale) => {
  setLocale(locale)
  isDropdownOpen.value = false
}
</script>

<style scoped>
.language-switcher {
  position: relative;
}

.language-button {
  width: 100%;
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-2) var(--space-3);
  background: transparent;
  border: 1px solid var(--sidebar-border);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background-color 0.15s ease, color 0.15s ease;
  font-family: inherit;
  font-size: var(--text-sm);
  color: var(--sidebar-text);
}

.language-button:hover {
  background: var(--sidebar-item-hover);
  color: var(--sidebar-text-active);
}

.globe-icon {
  flex-shrink: 0;
}

.language-label {
  font-weight: var(--weight-medium);
  flex: 1;
  text-align: left;
}

/* Menu opens upward from the sidebar footer, so the closed chevron points up */
.chevron {
  transition: transform 0.2s ease;
  flex-shrink: 0;
  transform: rotate(180deg);
}

.chevron-open {
  transform: none;
}

.dropdown-menu {
  position: absolute;
  bottom: calc(100% + var(--space-2));
  left: 0;
  right: 0;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-md);
  z-index: 50;
  overflow: hidden;
}

.dropdown-item {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-3) var(--space-4);
  background: none;
  border: none;
  text-align: left;
  cursor: pointer;
  transition: background-color 0.15s ease;
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  color: var(--text);
}

.dropdown-item:hover {
  background: var(--surface-muted);
}

.dropdown-item.active {
  background: var(--accent-soft);
  color: var(--accent-text);
}

.language-name {
  flex: 1;
}

.check-icon {
  color: var(--accent-text);
  flex-shrink: 0;
}

/* Collapsed rail (desktop only): globe icon only, menu opens to the right of the rail.
   App.vue adds .is-collapsed to this component's root. (Ancestor selectors via :global inside @media
   were dropped by the SFC compiler, so the state is passed down as a class instead.) */
@media (min-width: 901px) {
  .language-switcher.is-collapsed .language-button {
    justify-content: center;
    padding-left: 0;
    padding-right: 0;
  }

  .language-switcher.is-collapsed .language-label,
  .language-switcher.is-collapsed .chevron {
    display: none;
  }

  .language-switcher.is-collapsed .dropdown-menu {
    bottom: 0;
    left: calc(100% + var(--space-2));
    right: auto;
    min-width: 160px;
  }
}
</style>
