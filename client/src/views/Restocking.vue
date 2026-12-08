<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="loadError" class="error">{{ loadError }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="budget-header">
          <label class="budget-label" for="budget-slider">{{ t('restocking.budgetLabel') }}</label>
          <div class="budget-value">{{ money(budget) }}</div>
        </div>
        <input
          id="budget-slider"
          v-model.number="budget"
          class="budget-slider"
          type="range"
          min="0"
          :max="maxBudget"
          :step="STEP"
        />
        <div class="budget-hint">{{ t('restocking.budgetHint', { amount: money(maxBudget) }) }}</div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.summary.spent') }}</div>
          <div class="stat-value">{{ money(orderTotal) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.summary.remaining') }}</div>
          <div class="stat-value">{{ money(budgetRemaining) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.summary.leadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { count: leadTimeDays }) }}</div>
        </div>
      </div>

      <div v-if="successOrder" class="banner banner-success" role="status">
        <span>{{ t('restocking.orderSuccess', { orderNumber: successOrder.order_number }) }}</span>
        <router-link to="/orders" class="banner-link">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="submitError" class="banner banner-error" role="alert">{{ submitError }}</div>

      <div class="card">
        <div class="card-header recommended-header">
          <h3 class="card-title">{{ t('restocking.recommendedTitle') }} ({{ recommendations.length }})</h3>
          <button
            type="button"
            class="place-order-btn"
            :disabled="recommendations.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="recommendations.length === 0" class="empty-state">
          {{ t('restocking.noRecommendations') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.shortfall') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineCost') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="rec in recommendations" :key="rec.sku">
                <td><strong>{{ rec.sku }}</strong></td>
                <td>{{ translateProductName(rec.name) }}</td>
                <td>
                  <span :class="['badge', rec.trend]">{{ t(`trends.${rec.trend}`) }}</span>
                </td>
                <td class="num">{{ rec.shortfall }}</td>
                <td class="num"><strong>{{ rec.quantity }}</strong></td>
                <td class="num">{{ moneyExact(rec.unitCost) }}</td>
                <td class="num"><strong>{{ money(rec.lineCost) }}</strong></td>
                <td class="num">{{ t('restocking.days', { count: rec.leadTimeDays }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const STEP = 500

const { t, currentCurrency, translateProductName } = useI18n()

const loading = ref(true)
const loadError = ref(null)
const forecasts = ref([])
const budget = ref(0)

const submitting = ref(false)
const submitError = ref(null)
const successOrder = ref(null)

const money = (value) => formatCurrency(value, currentCurrency.value)
const moneyExact = (value) => formatCurrencyWithDecimals(value, currentCurrency.value, 2)

// Items that need restocking, with shortfall and priority (before budget is applied)
const eligibleItems = computed(() => {
  const items = []
  for (const f of forecasts.value) {
    if (f.trend === 'decreasing') continue
    const shortfall = Math.max(0, f.forecasted_demand - f.quantity_on_hand)
    if (shortfall <= 0) continue
    items.push({
      sku: f.item_sku,
      name: f.item_name,
      trend: f.trend,
      shortfall,
      unitCost: f.unit_cost,
      leadTimeDays: f.lead_time_days,
      priority: shortfall * (f.trend === 'increasing' ? 1.5 : 1.0)
    })
  }
  return items.sort((a, b) => b.priority - a.priority)
})

const maxBudget = computed(() => {
  const total = eligibleItems.value.reduce((sum, i) => sum + i.shortfall * i.unitCost, 0)
  return Math.ceil(total / STEP) * STEP
})

const recommendations = computed(() => {
  let remaining = budget.value
  const result = []
  for (const item of eligibleItems.value) {
    const fullCost = item.shortfall * item.unitCost
    let quantity = 0
    if (fullCost <= remaining) {
      quantity = item.shortfall
    } else if (item.unitCost > 0) {
      quantity = Math.floor(remaining / item.unitCost)
    }
    if (quantity <= 0) continue
    const lineCost = quantity * item.unitCost
    remaining -= lineCost
    result.push({ ...item, quantity, lineCost })
  }
  return result
})

const orderTotal = computed(() => recommendations.value.reduce((sum, r) => sum + r.lineCost, 0))
const budgetRemaining = computed(() => Math.max(0, budget.value - orderTotal.value))
const leadTimeDays = computed(() =>
  recommendations.value.reduce((max, r) => Math.max(max, r.leadTimeDays || 0), 0)
)

const loadData = async () => {
  try {
    loading.value = true
    loadError.value = null
    forecasts.value = await api.getDemandForecasts()
    const half = Math.round(maxBudget.value / 2 / STEP) * STEP
    budget.value = Math.min(half, maxBudget.value)
  } catch (err) {
    loadError.value = 'Failed to load demand forecasts: ' + err.message
    console.error('Load error:', err)
  } finally {
    loading.value = false
  }
}

const placeOrder = async () => {
  if (submitting.value || recommendations.value.length === 0) return
  submitting.value = true
  submitError.value = null
  successOrder.value = null
  try {
    successOrder.value = await api.createRestockingOrder({
      budget: budget.value,
      items: recommendations.value.map(r => ({ sku: r.sku, quantity: r.quantity }))
    })
  } catch (err) {
    submitError.value = err.response?.data?.detail || t('restocking.orderError')
    console.error('Order error:', err)
  } finally {
    submitting.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.budget-card {
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 1rem;
  flex-wrap: wrap;
  margin-bottom: 1rem;
}

.budget-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-value {
  font-size: 2rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #3b82f6;
  cursor: pointer;
}

.budget-hint {
  margin-top: 0.75rem;
  font-size: 0.875rem;
  color: #64748b;
}

.recommended-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
}

.place-order-btn {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.625rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  color: #64748b;
  cursor: not-allowed;
}

.banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
  padding: 0.875rem 1rem;
  border-radius: 8px;
  margin-bottom: 1.5rem;
  font-size: 0.875rem;
  font-weight: 500;
}

.banner-success {
  background: #d1fae5;
  border: 1px solid #10b981;
  color: #065f46;
}

.banner-error {
  background: #fee2e2;
  border: 1px solid #ef4444;
  color: #991b1b;
}

.banner-link {
  color: #065f46;
  font-weight: 600;
  text-decoration: underline;
}

.empty-state {
  padding: 2rem 1rem;
  text-align: center;
  color: #64748b;
}

th.num,
td.num {
  text-align: right;
  white-space: nowrap;
}

@media (max-width: 640px) {
  .budget-value {
    font-size: 1.5rem;
  }

  .place-order-btn {
    width: 100%;
  }
}
</style>
