<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card budget-card">
      <div class="budget-header">
        <label for="budget-slider" class="budget-label">{{ t('restocking.budget') }}</label>
        <span class="budget-value">{{ formatMoney(budget) }}</span>
      </div>
      <input
        id="budget-slider"
        v-model.number="budget"
        type="range"
        class="budget-slider"
        :min="BUDGET_MIN"
        :max="BUDGET_MAX"
        :step="BUDGET_STEP"
        :aria-label="t('restocking.budgetSlider')"
      />
      <div class="budget-scale">
        <span>{{ formatMoney(BUDGET_MIN) }}</span>
        <span>{{ formatMoney(BUDGET_MAX) }}</span>
      </div>
    </div>

    <div v-if="error" class="error">{{ error }}</div>

    <div class="stats-grid">
      <div class="stat-card info">
        <div class="stat-label">{{ t('restocking.budget') }}</div>
        <div class="stat-value">{{ formatMoney(budget) }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">{{ t('restocking.totalCost') }}</div>
        <div class="stat-value">{{ formatMoney(totalCost) }}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">{{ t('restocking.remaining') }}</div>
        <div class="stat-value">{{ formatMoney(remainingBudget) }}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.recommended') }} ({{ recommendations.length }})</h3>
        <button
          class="place-order-btn"
          :disabled="recommendations.length === 0 || submitting || loading"
          @click="placeOrder"
        >
          {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
        </button>
      </div>

      <div v-if="successMessage" class="success-message">{{ successMessage }}</div>

      <div v-if="loading && recommendations.length === 0" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="recommendations.length === 0 && !error" class="empty-state">
        {{ t('restocking.empty') }}
      </div>
      <div v-else-if="recommendations.length > 0" class="table-container">
        <table class="restocking-table">
          <thead>
            <tr>
              <th>{{ t('restocking.table.sku') }}</th>
              <th>{{ t('restocking.table.name') }}</th>
              <th class="num">{{ t('restocking.table.currentStock') }}</th>
              <th class="num">{{ t('restocking.table.forecastedDemand') }}</th>
              <th class="num">{{ t('restocking.table.quantity') }}</th>
              <th class="num">{{ t('restocking.table.unitCost') }}</th>
              <th class="num">{{ t('restocking.table.lineCost') }}</th>
              <th class="num">{{ t('restocking.table.leadTime') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in recommendations" :key="item.sku">
              <td><strong>{{ item.sku }}</strong></td>
              <td>{{ translateProductName(item.name) }}</td>
              <td class="num">{{ item.current_stock.toLocaleString() }}</td>
              <td class="num">{{ item.forecasted_demand.toLocaleString() }}</td>
              <td class="num"><strong>{{ item.quantity.toLocaleString() }}</strong></td>
              <td class="num">{{ formatMoney(item.unit_cost, 2) }}</td>
              <td class="num"><strong>{{ formatMoney(item.line_cost, 2) }}</strong></td>
              <td class="num">{{ t('restocking.days', { count: item.lead_time_days }) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'
import { appendSubmittedOrder } from '../utils/restockingOrders'

const BUDGET_MIN = 0
const BUDGET_MAX = 100000
const BUDGET_STEP = 500
const DEBOUNCE_MS = 300

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const budget = ref(20000)
    const loading = ref(false)
    const submitting = ref(false)
    const error = ref(null)
    const successMessage = ref('')
    const result = ref({ total_cost: 0, remaining_budget: 0, recommendations: [] })

    const recommendations = computed(() => result.value.recommendations)
    const totalCost = computed(() => result.value.total_cost)
    const remainingBudget = computed(() => result.value.remaining_budget)

    const formatMoney = (amount, decimals = 0) => {
      return formatCurrencyWithDecimals(amount, currentCurrency.value, decimals)
    }

    // Each request gets an id so a slow, older response cannot overwrite a newer one
    // when the slider is dragged quickly.
    let latestRequestId = 0
    let debounceTimer = null

    const loadRecommendations = async () => {
      const requestId = ++latestRequestId
      try {
        loading.value = true
        error.value = null
        const data = await api.getRestockingRecommendations(budget.value)
        if (requestId !== latestRequestId) return
        result.value = data
      } catch (err) {
        if (requestId !== latestRequestId) return
        error.value = t('restocking.loadError')
        console.error('Load error:', err)
      } finally {
        if (requestId === latestRequestId) loading.value = false
      }
    }

    // Debounce so dragging the slider does not fire a request per step
    watch(budget, () => {
      successMessage.value = ''
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, DEBOUNCE_MS)
    })

    const placeOrder = async () => {
      if (recommendations.value.length === 0) return
      try {
        submitting.value = true

        const createdAt = new Date()
        // The order is only complete once its slowest item arrives, so the
        // order's lead time is the longest lead time among its items, not the average.
        const leadTimeDays = Math.max(...recommendations.value.map(item => item.lead_time_days))
        const expectedDelivery = new Date(createdAt)
        expectedDelivery.setDate(expectedDelivery.getDate() + leadTimeDays)

        const order = {
          id: `RST-${Date.now()}-${Math.random().toString(36).slice(2, 6).toUpperCase()}`,
          created_at: createdAt.toISOString(),
          budget: budget.value,
          total_cost: totalCost.value,
          lead_time_days: leadTimeDays,
          expected_delivery: expectedDelivery.toISOString(),
          items: recommendations.value.map(item => ({
            sku: item.sku,
            name: item.name,
            quantity: item.quantity,
            unit_cost: item.unit_cost,
            line_cost: item.line_cost,
            lead_time_days: item.lead_time_days
          }))
        }

        // Client-side only: the API has no endpoint for creating orders
        appendSubmittedOrder(order)

        successMessage.value = t('restocking.success')
      } catch (err) {
        error.value = t('restocking.loadError')
        console.error('Place order error:', err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadRecommendations)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      BUDGET_MIN,
      BUDGET_MAX,
      BUDGET_STEP,
      budget,
      loading,
      submitting,
      error,
      successMessage,
      recommendations,
      totalCost,
      remainingBudget,
      formatMoney,
      translateProductName,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card {
  margin-bottom: 1.5rem;
}

.budget-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.budget-label {
  font-weight: 600;
  color: #0f172a;
}

.budget-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #0f172a;
  cursor: pointer;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: #64748b;
  margin-top: 0.25rem;
}

.restocking-table {
  width: 100%;
}

.restocking-table th.num,
.restocking-table td.num {
  text-align: right;
}

.place-order-btn {
  background: #0f172a;
  color: #fff;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-weight: 600;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.success-message {
  margin: 0.75rem 1rem;
  padding: 0.75rem 1rem;
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 6px;
  color: #166534;
}

.empty-state {
  padding: 2rem 1rem;
  text-align: center;
  color: #64748b;
}
</style>
