<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const { t, currentCurrency, currentLocale } = useI18n()

const MIN_BUDGET = 0
const MAX_BUDGET = 500000
const BUDGET_STEP = 5000
const DEBOUNCE_MS = 250

const budget = ref(100000)
const recommendation = ref(null)
const loading = ref(true)
const error = ref(null)

const submitting = ref(false)
const orderError = ref(null)
const placedOrder = ref(null)

const items = computed(() => recommendation.value?.items ?? [])
const totalCost = computed(() => recommendation.value?.total_cost ?? 0)
const remainingBudget = computed(() => recommendation.value?.remaining_budget ?? budget.value)
const canPlaceOrder = computed(() => items.value.length > 0 && !submitting.value)

const money = (amount) => formatCurrency(amount, currentCurrency.value)
const moneyExact = (amount) => formatCurrencyWithDecimals(amount, currentCurrency.value, 2)

const formatDate = (dateString) => {
  const date = new Date(dateString)
  if (isNaN(date.getTime())) return dateString
  return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric'
  })
}

// Only the latest request may write results, so fast slider moves can't show stale data
let requestId = 0

const loadRecommendations = async () => {
  const id = ++requestId
  try {
    loading.value = true
    error.value = null
    const data = await api.getRestockRecommendations(budget.value)
    if (id !== requestId) return
    recommendation.value = data
  } catch (err) {
    if (id !== requestId) return
    error.value = t('restocking.loadError') + ': ' + err.message
  } finally {
    if (id === requestId) loading.value = false
  }
}

// Debounce fetches while the slider is being dragged
let debounceTimer = null
watch(budget, () => {
  placedOrder.value = null
  orderError.value = null
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(loadRecommendations, DEBOUNCE_MS)
})

const placeOrder = async () => {
  if (!canPlaceOrder.value) return
  submitting.value = true
  orderError.value = null
  placedOrder.value = null
  try {
    const order = await api.createRestockOrder({
      budget: recommendation.value.budget,
      items: items.value.map(i => ({ sku: i.item_sku, quantity: i.quantity }))
    })
    placedOrder.value = order
    await loadRecommendations()
  } catch (err) {
    orderError.value = err.response?.data?.detail || t('restocking.orderFailed')
  } finally {
    submitting.value = false
  }
}

onMounted(loadRecommendations)
onBeforeUnmount(() => clearTimeout(debounceTimer))
</script>

<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card budget-card">
      <div class="budget-header">
        <span class="stat-label">{{ t('restocking.budget') }}</span>
        <span class="budget-value">{{ money(budget) }}</span>
      </div>
      <input
        v-model.number="budget"
        type="range"
        class="budget-slider"
        :min="MIN_BUDGET"
        :max="MAX_BUDGET"
        :step="BUDGET_STEP"
        :aria-label="t('restocking.budget')"
      />
      <div class="slider-scale">
        <span>{{ money(MIN_BUDGET) }}</span>
        <span>{{ money(MAX_BUDGET) }}</span>
      </div>
    </div>

    <div v-if="error" class="error">{{ error }}</div>
    <div v-else-if="loading && !recommendation" class="loading">{{ t('common.loading') }}</div>
    <div v-else>
      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ money(totalCost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ money(remainingBudget) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.itemsRecommended') }}</div>
          <div class="stat-value">{{ items.length }}</div>
        </div>
      </div>

      <div :class="['card', { refreshing: loading }]">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendedItems') }}</h3>
          <button
            type="button"
            class="place-order-btn"
            :disabled="!canPlaceOrder"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="placedOrder" class="notice success" role="status">
          {{ t('restocking.orderPlaced', {
            orderNumber: placedOrder.order_number,
            date: formatDate(placedOrder.expected_delivery)
          }) }}
        </div>
        <div v-if="orderError" class="error" role="alert">{{ orderError }}</div>

        <div v-if="items.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.forecastedDemand') }}</th>
                <th class="num">{{ t('restocking.table.onHand') }}</th>
                <th class="num">{{ t('restocking.table.shortfall') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.item_sku">
                <td><strong>{{ item.item_sku }}</strong></td>
                <td>{{ item.item_name }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td class="num">{{ item.forecasted_demand.toLocaleString() }}</td>
                <td class="num">{{ item.quantity_on_hand.toLocaleString() }}</td>
                <td class="num">{{ item.shortfall.toLocaleString() }}</td>
                <td class="num"><strong>{{ item.quantity.toLocaleString() }}</strong></td>
                <td class="num">{{ moneyExact(item.unit_cost) }}</td>
                <td class="num"><strong>{{ moneyExact(item.line_total) }}</strong></td>
                <td class="num">{{ t('restocking.days', { days: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.budget-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.budget-header .stat-label {
  margin-bottom: 0;
}

.budget-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
}

.budget-slider {
  width: 100%;
  accent-color: #2563eb;
  cursor: pointer;
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: #64748b;
  margin-top: 0.25rem;
}

.refreshing {
  opacity: 0.6;
  transition: opacity 0.15s ease;
}

.num {
  text-align: right;
  white-space: nowrap;
}

.place-order-btn {
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.625rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  color: #64748b;
  cursor: not-allowed;
}

.notice.success {
  background: #d1fae5;
  border: 1px solid #a7f3d0;
  color: #065f46;
  padding: 0.875rem 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  font-size: 0.938rem;
}

.empty-state {
  text-align: center;
  padding: 2.5rem 1rem;
  color: #64748b;
  font-size: 0.938rem;
}
</style>
