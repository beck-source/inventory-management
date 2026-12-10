<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatCurrency(budget, currentCurrency) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ formatCurrency(totalCost, currentCurrency) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatCurrency(remainingBudget, currentCurrency) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.leadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { count: maxLeadTime }) }}</div>
        </div>
      </div>

      <div v-if="gapItems.length === 0" class="card">
        <div class="empty-state">{{ t('restocking.noGap') }}</div>
      </div>
      <template v-else>
        <div class="card">
          <div class="card-header">
            <h3 class="card-title">{{ t('restocking.budgetLabel') }}</h3>
            <span class="budget-value">{{ formatCurrency(budget, currentCurrency) }}</span>
          </div>
          <div class="slider-wrap">
            <input
              v-model.number="budget"
              type="range"
              class="budget-slider"
              :min="0"
              :max="sliderMax"
              :step="sliderStep"
              :style="{ '--fill': fillPercent + '%' }"
              :aria-label="t('restocking.budgetLabel')"
            />
            <div class="slider-scale">
              <span>{{ formatCurrency(0, currentCurrency) }}</span>
              <span>{{ formatCurrency(sliderMax, currentCurrency) }}</span>
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <h3 class="card-title">{{ t('restocking.recommended') }} ({{ recommendation.length }})</h3>
            <button
              type="button"
              class="place-order-btn"
              :disabled="recommendation.length === 0 || submitting"
              @click="placeOrder"
            >
              {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
            </button>
          </div>

          <div v-if="submitError" class="error submit-feedback">{{ submitError }}</div>
          <div v-if="confirmation" class="confirmation submit-feedback">
            <strong>{{ t('restocking.successTitle') }}</strong>
            <div class="confirmation-meta">
              <span>{{ t('restocking.orderNumber') }}: {{ confirmation.order_number }}</span>
              <span>{{ t('restocking.totalCost') }}: {{ formatCurrency(confirmation.total_cost, currentCurrency) }}</span>
              <span>{{ t('restocking.leadTime') }}: {{ t('restocking.days', { count: confirmation.lead_time_days }) }}</span>
            </div>
            <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
          </div>

          <div v-if="recommendation.length === 0" class="empty-state">{{ t('restocking.noRecommendation') }}</div>
          <div v-else class="table-container">
            <table>
              <thead>
                <tr>
                  <th>{{ t('restocking.table.sku') }}</th>
                  <th>{{ t('restocking.table.itemName') }}</th>
                  <th>{{ t('restocking.table.supplier') }}</th>
                  <th class="num">{{ t('restocking.table.quantity') }}</th>
                  <th class="num">{{ t('restocking.table.unitCost') }}</th>
                  <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                  <th class="num">{{ t('restocking.table.leadTime') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="line in recommendation" :key="line.item_sku">
                  <td><strong>{{ line.item_sku }}</strong></td>
                  <td>{{ line.item_name }}</td>
                  <td>{{ line.supplier_name }}</td>
                  <td class="num">{{ line.quantity.toLocaleString() }}</td>
                  <td class="num">{{ formatCurrencyWithDecimals(line.unit_cost, currentCurrency, 2) }}</td>
                  <td class="num"><strong>{{ formatCurrency(line.line_total, currentCurrency) }}</strong></td>
                  <td class="num">{{ t('restocking.days', { count: line.lead_time_days }) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const budget = ref(0)
    const submitting = ref(false)
    const submitError = ref(null)
    const confirmation = ref(null)

    const gapItems = computed(() => {
      return forecasts.value
        .map(item => {
          const gap = Number(item.forecasted_demand) - Number(item.current_demand)
          const unitCost = Number(item.unit_cost)
          return { ...item, gap, cost: gap * unitCost }
        })
        .filter(item => Number.isFinite(item.gap) && item.gap > 0 && Number.isFinite(item.cost) && item.unit_cost > 0)
        .sort((a, b) => b.gap - a.gap)
    })

    const totalGapCost = computed(() => gapItems.value.reduce((sum, i) => sum + i.cost, 0))

    const sliderStep = computed(() => 100)
    const sliderMax = computed(() => {
      const step = sliderStep.value
      return Math.max(step, Math.ceil(totalGapCost.value / step) * step)
    })

    const recommendation = computed(() => {
      let remaining = budget.value
      const lines = []
      for (const item of gapItems.value) {
        const affordable = Math.floor(remaining / item.unit_cost)
        const quantity = Math.min(item.gap, affordable)
        if (quantity <= 0) continue
        const lineTotal = Math.round(quantity * item.unit_cost * 100) / 100
        remaining -= lineTotal
        lines.push({
          item_sku: item.item_sku,
          item_name: item.item_name,
          supplier_name: item.supplier_name,
          quantity,
          unit_cost: item.unit_cost,
          line_total: lineTotal,
          lead_time_days: item.lead_time_days
        })
      }
      return lines
    })

    const totalCost = computed(() =>
      Math.round(recommendation.value.reduce((sum, l) => sum + l.line_total, 0) * 100) / 100
    )
    const remainingBudget = computed(() => Math.max(0, Math.round((budget.value - totalCost.value) * 100) / 100))
    const maxLeadTime = computed(() =>
      recommendation.value.reduce((max, l) => Math.max(max, Number(l.lead_time_days) || 0), 0)
    )
    const fillPercent = computed(() => (sliderMax.value > 0 ? (budget.value / sliderMax.value) * 100 : 0))

    const loadForecasts = async () => {
      try {
        loading.value = true
        error.value = null
        forecasts.value = await api.getDemandForecasts()
        budget.value = Math.round(sliderMax.value / 2 / sliderStep.value) * sliderStep.value
      } catch (err) {
        error.value = 'Failed to load demand forecasts: ' + err.message
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (recommendation.value.length === 0 || submitting.value) return
      submitting.value = true
      submitError.value = null
      confirmation.value = null
      try {
        confirmation.value = await api.createRestockOrder({
          budget: budget.value,
          items: recommendation.value.map(l => ({ item_sku: l.item_sku, quantity: l.quantity }))
        })
      } catch (err) {
        const detail = err.response?.data?.detail
        const message = typeof detail === 'string' ? detail : (detail ? JSON.stringify(detail) : err.message)
        submitError.value = `${t('restocking.failed')}: ${message}`
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadForecasts)

    return {
      t,
      currentCurrency,
      loading,
      error,
      budget,
      submitting,
      submitError,
      confirmation,
      gapItems,
      sliderMax,
      sliderStep,
      recommendation,
      totalCost,
      remainingBudget,
      maxLeadTime,
      fillPercent,
      placeOrder,
      formatCurrency,
      formatCurrencyWithDecimals
    }
  }
}
</script>

<style scoped>
.budget-value {
  font-size: 1.25rem;
  font-weight: 600;
  color: #0f172a;
}

.slider-wrap {
  padding: 0.5rem 1.5rem 1.5rem;
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.budget-slider {
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: 20px;
  background: transparent;
  cursor: pointer;
  --fill: 50%;
}

.budget-slider:focus {
  outline: none;
}

/* WebKit / Blink */
.budget-slider::-webkit-slider-runnable-track {
  height: 6px;
  border-radius: 999px;
  background: linear-gradient(to right, #3b82f6 0%, #3b82f6 var(--fill), #e2e8f0 var(--fill), #e2e8f0 100%);
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 20px;
  height: 20px;
  margin-top: -7px;
  border-radius: 50%;
  background: #ffffff;
  border: 2px solid #3b82f6;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.25);
  transition: transform 0.1s;
}

.budget-slider:hover::-webkit-slider-thumb {
  transform: scale(1.1);
}

.budget-slider:focus-visible::-webkit-slider-thumb {
  box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.3);
}

/* Firefox */
.budget-slider::-moz-range-track {
  height: 6px;
  border-radius: 999px;
  background: #e2e8f0;
}

.budget-slider::-moz-range-progress {
  height: 6px;
  border-radius: 999px;
  background: #3b82f6;
}

.budget-slider::-moz-range-thumb {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #ffffff;
  border: 2px solid #3b82f6;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.25);
}

.budget-slider:focus-visible::-moz-range-thumb {
  box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.3);
}

.place-order-btn {
  padding: 0.5rem 1.25rem;
  background: #3b82f6;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  font-weight: 500;
  font-size: 0.875rem;
  cursor: pointer;
  transition: background 0.2s;
}

.place-order-btn:hover:not(:disabled) {
  background: #2563eb;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  color: #64748b;
  cursor: not-allowed;
}

.submit-feedback {
  margin: 0 1.5rem 1rem;
}

.confirmation {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  padding: 1rem;
  border: 1px solid #bbf7d0;
  background: #f0fdf4;
  color: #166534;
  border-radius: 8px;
}

.confirmation-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 1.5rem;
  font-size: 0.875rem;
}

.confirmation a {
  color: #2563eb;
  font-weight: 500;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.num {
  text-align: right;
}
</style>
