<template>
  <header class="topbar">
    <button
      v-if="showMenuButton"
      ref="menuButton"
      type="button"
      class="menu-button"
      :aria-label="t('nav.openMenu')"
      :aria-expanded="menuOpen"
      aria-controls="app-sidebar"
      @click="$emit('open-menu')"
    >
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
        <path d="M4 6h16M4 12h16M4 18h16" />
      </svg>
    </button>

    <div class="breadcrumb">
      <template v-if="context.group">
        <span class="breadcrumb-group">{{ context.group }}</span>
        <span class="breadcrumb-separator" aria-hidden="true">/</span>
      </template>
      <span class="breadcrumb-page">{{ context.page }}</span>
    </div>

    <div class="topbar-actions">
      <ProfileMenu
        @show-profile-details="$emit('show-profile-details')"
        @show-tasks="$emit('show-tasks')"
      />
    </div>
  </header>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute } from 'vue-router'
import ProfileMenu from './ProfileMenu.vue'
import { useI18n } from '../composables/useI18n'
import { navGroups, isNavActive } from '../navigation'

defineProps({
  showMenuButton: { type: Boolean, default: false },
  menuOpen: { type: Boolean, default: false }
})

defineEmits(['open-menu', 'show-profile-details', 'show-tasks'])

const route = useRoute()
const { t } = useI18n()
const menuButton = ref(null)

const context = computed(() => {
  for (const group of navGroups) {
    const item = group.items.find(entry => isNavActive(route.path, entry.to))
    if (item) {
      const page = t(item.labelKey)
      const groupName = group.labelKey ? t(group.labelKey) : ''
      // Avoid "Finance / Finance" when a group and its page share a name
      return { group: groupName === page ? '' : groupName, page }
    }
  }
  return { group: '', page: '' }
})

const focusMenuButton = () => menuButton.value?.focus()

defineExpose({ focusMenuButton })
</script>

<style scoped>
.topbar {
  position: sticky;
  top: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: var(--topbar-height);
  padding: 0 var(--space-6);
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border);
}

.menu-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  color: var(--text-primary);
  cursor: pointer;
}

.breadcrumb {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  min-width: 0;
  font-size: 0.875rem;
  white-space: nowrap;
  overflow: hidden;
}

.breadcrumb-group,
.breadcrumb-separator {
  color: var(--text-secondary);
}

.breadcrumb-page {
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
}

.topbar-actions {
  margin-left: auto;
}

.topbar-actions :deep(.profile-button) {
  padding: var(--space-1) var(--space-2);
}

@media (max-width: 1280px) {
  .topbar {
    padding: 0 var(--space-5);
  }
}

@media (max-width: 768px) {
  .topbar {
    padding: 0 var(--space-4);
  }

  .breadcrumb-group,
  .breadcrumb-separator,
  .topbar-actions :deep(.profile-name),
  .topbar-actions :deep(.profile-button .chevron) {
    display: none;
  }
}
</style>
