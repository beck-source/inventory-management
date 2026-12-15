<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budget') }}</h3>
          <span class="budget-readout">{{ formatMoney(budget) }}</span>
        </div>
        <input
          v-model.number="budget"
          class="budget-slider"
          type="range"
          min="0"
          :max="maxBudget"
          :step="step"
        />
        <div class="slider-scale">
          <span>{{ formatMoney(0) }}</span>
          <span>{{ t('restocking.budgetMax') }}: {{ formatMoney(maxBudget) }}</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.spent') }}</div>
          <div class="stat-value">{{ formatMoney(spent) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatMoney(remaining) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommended') }} ({{ recommendations.length }})</h3>
          <button class="place-order-btn" :disabled="!recommendations.length || submitting" @click="placeOrder">
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="orderError" class="error">{{ orderError }}</div>
        <div v-if="placedOrder" class="success-banner">
          {{ t('restocking.success', { orderNumber: placedOrder.order_number }) }}
          <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
        </div>

        <div v-if="!recommendations.length" class="loading">{{ t('restocking.none') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.growth') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in recommendations" :key="item.item_sku">
                <td>{{ item.item_sku }}</td>
                <td><strong>{{ item.item_name }}</strong></td>
                <td>{{ growthPercent(item) }}%</td>
                <td>{{ item.quantity }}</td>
                <td>{{ formatMoney(item.unit_cost) }}</td>
                <td><strong>{{ formatMoney(item.line_total) }}</strong></td>
                <td>{{ item.lead_time_days }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div v-if="notFunded.length" class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.notFunded') }} ({{ notFunded.length }})</h3>
          <span class="hint">{{ t('restocking.notFundedHint') }}</span>
        </div>
        <div class="table-container">
          <table>
            <tbody>
              <tr v-for="item in notFunded" :key="item.item_sku">
                <td>{{ item.item_sku }}</td>
                <td>{{ item.item_name }}</td>
                <td>{{ item.quantity }}</td>
                <td>{{ formatMoney(item.line_total) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency } = useI18n()

    const currencySymbol = computed(() => (currentCurrency.value === 'JPY' ? '¥' : '$'))
    const formatMoney = (n) => `${currencySymbol.value}${Math.round(n * 100) / 100 === Math.round(n) ? Math.round(n).toLocaleString() : n.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const budget = ref(0)
    const submitting = ref(false)
    const orderError = ref(null)
    const placedOrder = ref(null)

    const growthPercent = (item) => {
      if (!item.current_demand) return 0
      return (((item.forecasted_demand - item.current_demand) / item.current_demand) * 100).toFixed(1)
    }

    // Candidates ranked by forecast growth %, highest first. Items with a
    // 'decreasing' trend are excluded: we should not restock falling demand.
    // Quantity to order is the forecasted demand; line_total is priced client-side
    // for display only (the server recomputes the real price on submit).
    const ranked = computed(() => {
      const growth = (i) => (i.current_demand ? (i.forecasted_demand - i.current_demand) / i.current_demand : 0)
      return forecasts.value
        .filter(i => i.trend !== 'decreasing')
        .map(i => ({ ...i, quantity: i.forecasted_demand, line_total: i.forecasted_demand * i.unit_cost }))
        .sort((a, b) => growth(b) - growth(a))
    })

    // Slider max = cost of restocking every candidate, rounded up to the step
    const step = 100
    const maxBudget = computed(() => {
      const total = ranked.value.reduce((sum, i) => sum + i.line_total, 0)
      return Math.ceil(total / step) * step
    })

    // Greedy fill in ranked order. An item that does not fit is SKIPPED, not a
    // stop condition, so a cheaper, lower-ranked item can still use leftover budget.
    const allocation = computed(() => {
      let left = budget.value
      const funded = []
      const skipped = []
      for (const item of ranked.value) {
        if (item.line_total <= left) {
          funded.push(item)
          left -= item.line_total
        } else {
          skipped.push(item)
        }
      }
      return { funded, skipped }
    })

    const recommendations = computed(() => allocation.value.funded)
    const notFunded = computed(() => allocation.value.skipped)
    const spent = computed(() => recommendations.value.reduce((sum, i) => sum + i.line_total, 0))
    const remaining = computed(() => budget.value - spent.value)

    const loadForecasts = async () => {
      try {
        loading.value = true
        forecasts.value = await api.getDemandForecasts()
        budget.value = Math.round(maxBudget.value / 2 / step) * step
      } catch (err) {
        error.value = 'Failed to load demand forecasts: ' + err.message
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      submitting.value = true
      orderError.value = null
      placedOrder.value = null
      try {
        placedOrder.value = await api.createRestockOrder({
          budget: budget.value,
          items: recommendations.value.map(i => ({ sku: i.item_sku, quantity: i.quantity }))
        })
      } catch (err) {
        orderError.value = err.response?.data?.detail || t('restocking.failed') + ': ' + err.message
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadForecasts)

    return {
      t, loading, error, budget, step, maxBudget, recommendations, notFunded,
      spent, remaining, submitting, orderError, placedOrder,
      growthPercent, formatMoney, placeOrder
    }
  }
}
</script>

<style scoped>
.budget-readout {
  font-size: 1.5rem;
  font-weight: 700;
  color: #2563eb;
}

.budget-slider {
  width: 100%;
  accent-color: #2563eb;
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  color: #64748b;
  font-size: 0.813rem;
  margin-top: 0.375rem;
}

.hint {
  color: #64748b;
  font-size: 0.813rem;
}

.place-order-btn {
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.success-banner {
  background: #d1fae5;
  border: 1px solid #a7f3d0;
  color: #065f46;
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  font-size: 0.938rem;
  display: flex;
  gap: 1rem;
  align-items: center;
}

.success-banner a {
  color: #1e40af;
  font-weight: 600;
}
</style>
