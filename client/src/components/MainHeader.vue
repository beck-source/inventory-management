<template>
  <header class="main-header">
    <div class="header-content">
      <h1 class="page-title">{{ t('nav.companyName') }}</h1>
      <div class="header-spacer"></div>
      <LanguageSwitcher />
      <ProfileMenu @show-profile-details="$emit('show-profile-details')" @show-tasks="$emit('show-tasks')" />
    </div>
  </header>
</template>

<script setup>
import { useI18n } from '../composables/useI18n'
import LanguageSwitcher from './LanguageSwitcher.vue'
import ProfileMenu from './ProfileMenu.vue'

const { t } = useI18n()

defineEmits(['show-profile-details', 'show-tasks'])
</script>

<style scoped>
.main-header {
  background: #ffffff;
  border-bottom: 1px solid #e2e8f0;
  padding: 1rem 2rem;
  position: sticky;
  top: 0;
  z-index: 50;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);
}

.header-content {
  display: flex;
  align-items: center;
  gap: 1rem;
  max-width: 100%;
}

.page-title {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
  margin: 0;
  white-space: nowrap;
}

.header-spacer {
  flex: 1;
}
</style>
