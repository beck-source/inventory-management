<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="loadError" class="error">{{ loadError }}</div>
    <template v-else>
      <section class="budget-card">
        <div class="budget-heading">
          <div>
            <h3>{{ t('restocking.budgetTitle') }}</h3>
            <p>{{ t('restocking.budgetDescription') }}</p>
          </div>
          <div class="budget-amount">{{ formatUsd(budget) }}</div>
        </div>
        <label class="budget-label" for="restock-budget">{{ t('restocking.budget') }} <span>USD</span></label>
        <input
          id="restock-budget"
          v-model.number="budget"
          class="budget-slider"
          type="range"
          min="0"
          :max="budgetMaximum"
          step="1"
          :disabled="recommendations.length === 0"
        >
        <div class="budget-range">
          <span>$0</span>
          <span>{{ t('restocking.availableRecommendations') }}: {{ formatUsd(totalRecommendationCost) }}</span>
          <span>{{ formatUsd(budgetMaximum) }}</span>
        </div>

        <fieldset class="selection-mode">
          <legend>{{ t('restocking.selectionMode') }}</legend>
          <label>
            <input v-model="selectionMode" type="radio" value="automatic">
            {{ t('restocking.automatic') }}
          </label>
          <label>
            <input v-model="selectionMode" type="radio" value="manual">
            {{ t('restocking.manual') }}
          </label>
        </fieldset>
        <p v-if="selectionMode === 'automatic'" class="mode-hint">{{ t('restocking.automaticHint') }}</p>
      </section>

      <div v-if="submitError" class="error submit-message" role="alert">{{ submitError }}</div>
      <div v-if="submitSuccess" class="success-message" role="status">{{ submitSuccess }}</div>

      <section class="card recommendation-card">
        <div class="card-header recommendation-header">
          <div>
            <h3 class="card-title">{{ t('restocking.recommendations') }}</h3>
            <p>{{ t('restocking.recommendationCount', { count: selectedRecommendations.length }) }}</p>
          </div>
          <div class="order-total">
            <span>{{ t('restocking.selectedTotal') }}</span>
            <strong>{{ formatUsd(selectedTotal) }}</strong>
          </div>
        </div>

        <div v-if="recommendations.length === 0" class="empty-state">{{ t('restocking.noRecommendations') }}</div>
        <div v-else class="table-container">
          <table class="recommendations-table">
            <thead>
              <tr>
                <th>{{ t('restocking.table.select') }}</th>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th class="numeric">{{ t('restocking.table.currentDemand') }}</th>
                <th class="numeric">{{ t('restocking.table.forecastedDemand') }}</th>
                <th class="numeric">{{ t('restocking.table.uplift') }}</th>
                <th class="numeric">{{ t('restocking.table.quantity') }}</th>
                <th class="numeric">{{ t('restocking.table.unitCost') }}</th>
                <th class="numeric">{{ t('restocking.table.estimatedCost') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in recommendations"
                :key="item.sku"
                :class="{ 'over-budget-row': isSelected(item) && !fitsBudget }"
              >
                <td>
                  <input
                    type="checkbox"
                    :aria-label="t('restocking.selectItem', { name: translateProductName(item.name) })"
                    :checked="isSelected(item)"
                    :disabled="selectionMode === 'automatic'"
                    @change="toggleSelection(item.sku)"
                  >
                </td>
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td class="numeric">{{ item.current_demand }}</td>
                <td class="numeric">{{ item.forecasted_demand }}</td>
                <td class="numeric uplift">+{{ demandUplift(item) }}</td>
                <td class="numeric">{{ item.quantity }}</td>
                <td class="numeric">{{ formatUsd(item.unit_cost) }}</td>
                <td class="numeric"><strong>{{ formatUsd(item.estimated_cost) }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="order-actions">
          <p v-if="selectionMode === 'manual' && !fitsBudget" class="budget-warning" role="alert">
            {{ t('restocking.overBudget') }}
          </p>
          <button
            class="place-order-button"
            type="button"
            :disabled="submitting || selectedRecommendations.length === 0 || !fitsBudget"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
        </div>
      </section>
    </template>
  </div>
</template>

<script>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restocking',
  setup() {
    const { t, translateProductName } = useI18n()
    const loading = ref(true)
    const loadError = ref('')
    const submitError = ref('')
    const submitSuccess = ref('')
    const recommendations = ref([])
    const budget = ref(0)
    const selectionMode = ref('automatic')
    const manuallySelectedSkus = ref([])
    const submitting = ref(false)

    const totalRecommendationCost = computed(() => recommendations.value.reduce(
      (total, item) => total + Number(item.estimated_cost || 0), 0
    ))
    const budgetMaximum = computed(() => Math.max(1, Math.ceil(totalRecommendationCost.value)))

    const automaticRecommendations = computed(() => {
      let remaining = budget.value
      // Prioritize larger demand uplifts, taking only complete recommendation quantities that fit.
      return [...recommendations.value]
        .sort((a, b) => demandUplift(b) - demandUplift(a) || a.sku.localeCompare(b.sku))
        .filter((item) => {
          const cost = Number(item.estimated_cost) || 0
          if (cost > remaining) return false
          remaining -= cost
          return true
        })
    })

    const selectedRecommendations = computed(() => {
      if (selectionMode.value === 'automatic') return automaticRecommendations.value
      const selected = new Set(manuallySelectedSkus.value)
      return recommendations.value.filter(item => selected.has(item.sku))
    })
    const selectedTotal = computed(() => selectedRecommendations.value.reduce(
      (total, item) => total + Number(item.estimated_cost || 0), 0
    ))
    const fitsBudget = computed(() => selectedTotal.value <= budget.value + 0.000001)

    const demandUplift = (item) => Math.max(0, Number(item.forecasted_demand) - Number(item.current_demand))
    const isSelected = (item) => selectedRecommendations.value.some(selected => selected.sku === item.sku)
    const formatUsd = (amount) => new Intl.NumberFormat('en-US', {
      style: 'currency', currency: 'USD', maximumFractionDigits: 2
    }).format(Number(amount) || 0)

    const loadRecommendations = async () => {
      try {
        loading.value = true
        loadError.value = ''
        recommendations.value = await api.getRestockingRecommendations()
        budget.value = Math.min(budgetMaximum.value, Math.ceil(totalRecommendationCost.value))
      } catch (err) {
        loadError.value = `${t('restocking.loadError')}: ${err.message}`
      } finally {
        loading.value = false
      }
    }

    const toggleSelection = (sku) => {
      manuallySelectedSkus.value = manuallySelectedSkus.value.includes(sku)
        ? manuallySelectedSkus.value.filter(selectedSku => selectedSku !== sku)
        : [...manuallySelectedSkus.value, sku]
      submitError.value = ''
      submitSuccess.value = ''
    }

    const placeOrder = async () => {
      if (submitting.value || !selectedRecommendations.value.length || !fitsBudget.value) return
      try {
        submitting.value = true
        submitError.value = ''
        submitSuccess.value = ''
        await api.createRestockingOrder({
          budget: budget.value,
          items: selectedRecommendations.value.map(item => ({ sku: item.sku, quantity: item.quantity }))
        })
        manuallySelectedSkus.value = []
        submitSuccess.value = t('restocking.orderPlaced')
      } catch (err) {
        submitError.value = `${t('restocking.submitError')}: ${err.response?.data?.detail || err.message}`
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadRecommendations)

    return {
      t,
      loading,
      loadError,
      submitError,
      submitSuccess,
      recommendations,
      budget,
      budgetMaximum,
      totalRecommendationCost,
      selectionMode,
      submitting,
      selectedRecommendations,
      selectedTotal,
      fitsBudget,
      demandUplift,
      isSelected,
      formatUsd,
      translateProductName,
      toggleSelection,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card,
.recommendation-card {
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
}

.budget-card {
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-heading,
.recommendation-header,
.order-actions,
.budget-range {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.budget-heading h3 {
  color: #0f172a;
  font-size: 1.125rem;
  margin-bottom: 0.35rem;
}

.budget-heading p,
.recommendation-header p,
.mode-hint {
  color: #64748b;
  font-size: 0.875rem;
}

.budget-amount {
  color: #1d4ed8;
  font-size: 1.75rem;
  font-weight: 750;
  white-space: nowrap;
}

.budget-label {
  display: flex;
  justify-content: space-between;
  margin-top: 1.5rem;
  color: #334155;
  font-size: 0.875rem;
  font-weight: 600;
}

.budget-label span {
  color: #64748b;
  font-weight: 500;
}

.budget-slider {
  width: 100%;
  margin: 0.75rem 0 0.25rem;
  accent-color: #2563eb;
}

.budget-range {
  color: #64748b;
  font-size: 0.75rem;
}

.selection-mode {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1.25rem;
  border: 0;
  margin-top: 1.25rem;
}

.selection-mode legend {
  float: left;
  margin-right: 1rem;
  color: #334155;
  font-size: 0.875rem;
  font-weight: 600;
}

.selection-mode label {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  color: #475569;
  font-size: 0.875rem;
}

.mode-hint {
  margin-top: 0.75rem;
}

.recommendation-card {
  overflow: hidden;
}

.recommendation-header {
  padding: 1.25rem 1.5rem;
  border-bottom: 1px solid #e2e8f0;
}

.recommendation-header .card-title {
  margin-bottom: 0.3rem;
}

.order-total {
  display: grid;
  gap: 0.25rem;
  text-align: right;
}

.order-total span {
  color: #64748b;
  font-size: 0.75rem;
}

.order-total strong {
  color: #0f172a;
  font-size: 1.125rem;
}

.recommendations-table {
  min-width: 900px;
}

.recommendations-table th,
.recommendations-table td {
  white-space: nowrap;
}

.numeric {
  text-align: right;
}

.uplift {
  color: #059669;
  font-weight: 700;
}

.over-budget-row {
  background: #fff7ed;
}

.empty-state {
  padding: 2.5rem 1rem;
  color: #64748b;
  text-align: center;
}

.order-actions {
  padding: 1rem 1.5rem;
  border-top: 1px solid #e2e8f0;
}

.place-order-button {
  border: 0;
  border-radius: 8px;
  padding: 0.75rem 1.25rem;
  background: #2563eb;
  color: white;
  font: inherit;
  font-weight: 650;
  cursor: pointer;
  transition: background 0.15s ease;
}

.place-order-button:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-button:disabled {
  background: #94a3b8;
  cursor: not-allowed;
}

.budget-warning,
.error {
  color: #b91c1c;
  font-size: 0.875rem;
}

.success-message {
  margin-bottom: 1rem;
  padding: 0.875rem 1rem;
  border: 1px solid #a7f3d0;
  border-radius: 8px;
  background: #ecfdf5;
  color: #047857;
}

.submit-message {
  margin-bottom: 1rem;
}

@media (max-width: 640px) {
  .budget-heading,
  .recommendation-header,
  .order-actions {
    align-items: flex-start;
    flex-direction: column;
  }

  .order-total {
    text-align: left;
  }

  .budget-range span:nth-child(2) {
    display: none;
  }
}
</style>
