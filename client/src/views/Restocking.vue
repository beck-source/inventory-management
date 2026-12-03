<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency as formatCurrencyUtil, formatCurrencyWithDecimals } from '../utils/currency'

const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

const BUDGET_MIN = 0
const BUDGET_MAX = 50000
const BUDGET_STEP = 500

const budget = ref(10000)
const recommendation = ref(null)
const loading = ref(true)
const error = ref(null)
const submitting = ref(false)
const submitError = ref(null)
const placedOrder = ref(null)

let debounceTimer = null
let requestSeq = 0

const items = computed(() => recommendation.value?.items ?? [])
const hasItems = computed(() => items.value.length > 0)
const canSubmit = computed(() => hasItems.value && !submitting.value && !loading.value)

const formatCurrency = (value) => formatCurrencyUtil(value, currentCurrency.value)
const formatUnitCost = (value) => formatCurrencyWithDecimals(value, currentCurrency.value, 2)

const formatDate = (dateString) => {
  const date = new Date(dateString)
  if (isNaN(date.getTime())) return '-'
  const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
  return date.toLocaleDateString(locale, { year: 'numeric', month: 'short', day: 'numeric' })
}

const categoryLabel = (category) => {
  const keyMap = {
    'circuit boards': 'circuitBoards',
    'sensors': 'sensors',
    'actuators': 'actuators',
    'controllers': 'controllers',
    'power supplies': 'powerSupplies'
  }
  const key = keyMap[String(category || '').toLowerCase()]
  return key ? t(`categories.${key}`) : category
}

const loadRecommendations = async () => {
  const seq = ++requestSeq
  loading.value = true
  error.value = null
  try {
    const data = await api.getRestockingRecommendations(budget.value)
    if (seq !== requestSeq) return
    recommendation.value = data
  } catch (err) {
    if (seq !== requestSeq) return
    error.value = err.response?.data?.detail || t('restocking.loadError')
    console.error('Failed to load recommendations:', err)
  } finally {
    if (seq === requestSeq) loading.value = false
  }
}

const onBudgetInput = () => {
  placedOrder.value = null
  submitError.value = null
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(loadRecommendations, 250)
}

const placeOrder = async () => {
  if (!canSubmit.value) return
  submitting.value = true
  submitError.value = null
  try {
    placedOrder.value = await api.placeRestockingOrder({
      budget: budget.value,
      items: items.value.map(item => ({ sku: item.sku, quantity: item.quantity }))
    })
  } catch (err) {
    const detail = err.response?.data?.detail
    submitError.value = typeof detail === 'string' ? detail : t('restocking.orderError')
    console.error('Failed to place order:', err)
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

    <div class="card">
      <div class="budget-row">
        <label for="budget-slider" class="budget-label">{{ t('restocking.budgetLabel') }}</label>
        <div class="budget-value">{{ formatCurrency(budget) }}</div>
      </div>
      <input
        id="budget-slider"
        v-model.number="budget"
        type="range"
        class="budget-slider"
        :min="BUDGET_MIN"
        :max="BUDGET_MAX"
        :step="BUDGET_STEP"
        @input="onBudgetInput"
      />
      <div class="budget-scale">
        <span>{{ formatCurrency(BUDGET_MIN) }}</span>
        <span>{{ formatCurrency(BUDGET_MAX) }}</span>
      </div>
    </div>

    <div v-if="placedOrder" class="confirmation" role="status">
      <div class="confirmation-title">{{ t('restocking.orderPlaced') }}</div>
      <div class="confirmation-details">
        <span>{{ t('restocking.orderId') }}: <strong>{{ placedOrder.id }}</strong></span>
        <span>{{ t('restocking.expectedDelivery') }}: <strong>{{ formatDate(placedOrder.expected_delivery) }}</strong></span>
        <span>{{ t('restocking.totalCost') }}: <strong>{{ formatCurrency(placedOrder.total_cost) }}</strong></span>
      </div>
      <router-link to="/orders" class="confirmation-link">{{ t('restocking.viewOrders') }}</router-link>
    </div>

    <div v-if="submitError" class="error" role="alert">{{ submitError }}</div>

    <div v-if="loading && !recommendation" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <template v-else>
      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ formatCurrency(recommendation?.total_cost ?? 0) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ formatCurrency(recommendation?.remaining_budget ?? 0) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.leadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { count: recommendation?.lead_time_days ?? 0 }) }}</div>
        </div>
      </div>

      <div class="card" :class="{ refreshing: loading }">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendedItems') }} ({{ items.length }})</h3>
          <button
            type="button"
            class="place-order-btn"
            :disabled="!canSubmit"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="!hasItems" class="empty-state">{{ t('restocking.emptyState') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.category') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>{{ categoryLabel(item.category) }}</td>
                <td class="num">{{ item.quantity.toLocaleString() }}</td>
                <td class="num">{{ formatUnitCost(item.unit_cost) }}</td>
                <td class="num"><strong>{{ formatCurrency(item.line_total) }}</strong></td>
                <td class="num">{{ t('restocking.days', { count: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: var(--space-4);
  margin-bottom: var(--space-3);
}

.budget-label {
  font-size: var(--text-xs);
  font-weight: 600;
  color: var(--color-text-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-value {
  font-size: var(--text-2xl);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.budget-slider {
  width: 100%;
  accent-color: var(--color-primary);
  cursor: pointer;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  margin-top: var(--space-1);
}

.num {
  text-align: right;
}

.refreshing {
  opacity: 0.6;
  transition: opacity 0.15s ease;
}

.place-order-btn {
  height: 36px;
  flex-shrink: 0;
  background: var(--color-primary);
  color: #ffffff;
  border: none;
  border-radius: var(--radius-md);
  padding: 0 var(--space-5);
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: 600;
  white-space: nowrap;
  cursor: pointer;
  transition: background-color var(--transition);
}

.place-order-btn:hover:not(:disabled) {
  background: var(--color-primary-hover);
}

.place-order-btn:disabled {
  background: var(--color-border-strong);
  color: var(--color-text-muted);
  cursor: not-allowed;
}

.empty-state {
  text-align: center;
  padding: var(--space-10) var(--space-4);
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.confirmation {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #065f46;
  padding: var(--space-4) var(--space-5);
  border-radius: var(--radius-md);
  margin-bottom: var(--space-6);
}

.confirmation-title {
  font-weight: 700;
  margin-bottom: 0.375rem;
}

.confirmation-details {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1.5rem;
  font-size: 0.875rem;
  margin-bottom: 0.5rem;
}

.confirmation-link {
  color: var(--color-primary);
  font-weight: 600;
  font-size: 0.875rem;
  text-decoration: none;
}

.confirmation-link:hover {
  text-decoration: underline;
}
</style>
