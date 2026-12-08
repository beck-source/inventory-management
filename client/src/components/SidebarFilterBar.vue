<template>
  <div class="sidebar-filter-bar">
    <div class="filter-group">
      <label>{{ t('filters.timePeriod') }}</label>
      <select v-model="selectedPeriod" class="filter-select">
        <option value="all">{{ t('filters.allMonths') }}</option>
        <option value="2025-01">{{ t('months.january') }}</option>
        <option value="2025-02">{{ t('months.february') }}</option>
        <option value="2025-03">{{ t('months.march') }}</option>
        <option value="2025-04">{{ t('months.april') }}</option>
        <option value="2025-05">{{ t('months.may') }}</option>
        <option value="2025-06">{{ t('months.june') }}</option>
        <option value="2025-07">{{ t('months.july') }}</option>
        <option value="2025-08">{{ t('months.august') }}</option>
        <option value="2025-09">{{ t('months.september') }}</option>
        <option value="2025-10">{{ t('months.october') }}</option>
        <option value="2025-11">{{ t('months.november') }}</option>
        <option value="2025-12">{{ t('months.december') }}</option>
      </select>
    </div>

    <div class="filter-group">
      <label>{{ t('filters.location') }}</label>
      <select v-model="selectedLocation" class="filter-select">
        <option value="all">{{ t('filters.all') }}</option>
        <option value="San Francisco">{{ t('warehouses.sanFrancisco') }}</option>
        <option value="London">{{ t('warehouses.london') }}</option>
        <option value="Tokyo">{{ t('warehouses.tokyo') }}</option>
      </select>
    </div>

    <div class="filter-group">
      <label>{{ t('filters.category') }}</label>
      <select v-model="selectedCategory" class="filter-select">
        <option value="all">{{ t('filters.all') }}</option>
        <option value="circuit boards">{{ t('categories.circuitBoards') }}</option>
        <option value="sensors">{{ t('categories.sensors') }}</option>
        <option value="actuators">{{ t('categories.actuators') }}</option>
        <option value="controllers">{{ t('categories.controllers') }}</option>
        <option value="power supplies">{{ t('categories.powerSupplies') }}</option>
      </select>
    </div>

    <div class="filter-group">
      <label>{{ t('filters.orderStatus') }}</label>
      <select v-model="selectedStatus" class="filter-select">
        <option value="all">{{ t('filters.all') }}</option>
        <option value="delivered">{{ t('status.delivered') }}</option>
        <option value="shipped">{{ t('status.shipped') }}</option>
        <option value="processing">{{ t('status.processing') }}</option>
        <option value="backordered">{{ t('status.backordered') }}</option>
      </select>
    </div>

    <button
      class="reset-filters-btn"
      @click="resetFilters"
      :disabled="!hasActiveFilters"
      :title="t('filters.reset') || 'Reset filters'"
    >
      ↻ Reset
    </button>
  </div>
</template>

<script setup>
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'

const { 
  selectedPeriod,
  selectedLocation,
  selectedCategory,
  selectedStatus,
  hasActiveFilters,
  resetFilters
} = useFilters()

const { t } = useI18n()
</script>

<style scoped>
.sidebar-filter-bar {
  padding: 1rem;
  border-top: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  background: #f8fafc;
}

.filter-group {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.filter-group label {
  font-size: 0.75rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.filter-select {
  padding: 0.5rem 0.75rem;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-size: 0.813rem;
  color: #0f172a;
  background: white;
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
}

.filter-select:hover {
  border-color: #94a3b8;
}

.filter-select:focus {
  outline: none;
  border-color: #2563eb;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1);
}

.reset-filters-btn {
  padding: 0.5rem 0.75rem;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  font-size: 0.813rem;
  font-weight: 600;
  color: #64748b;
  cursor: pointer;
  transition: all 0.2s;
  margin-top: 0.5rem;
  font-family: inherit;
}

.reset-filters-btn:hover:not(:disabled) {
  background: #e2e8f0;
  border-color: #cbd5e1;
  color: #0f172a;
}

.reset-filters-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
