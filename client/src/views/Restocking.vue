<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, convertAmount } from '../utils/currency'

const { t, currentCurrency, translateProductName } = useI18n()

const SLIDER_STEP = 100
const DEBOUNCE_MS = 250

const loading = ref(true)
const error = ref(null)
const fetchError = ref(null)
const submitError = ref(null)

// Budget is always kept in USD; display converts via formatMoney.
const budget = ref(0)
const sliderMax = ref(0)
const items = ref([])
// Map keyed by sku: { selected: bool, quantity: number }
const selection = ref({})

const submitting = ref(false)
const placedOrder = ref(null)

let debounceTimer = null
// Monotonic request counter used to ignore stale responses.
let requestCounter = 0
// Budget of the most recently requested fetch; stops the watcher from re-fetching
// after we set the initial default budget programmatically.
let lastRequestedBudget = null

const formatMoney = (usd) => formatCurrency(convertAmount(usd, currentCurrency.value), currentCurrency.value)

const getTrendClass = (trend) => {
  const map = { increasing: 'increasing', stable: 'stable', decreasing: 'decreasing' }
  return map[trend] || 'stable'
}

const trendLabel = (trend) => {
  return ['increasing', 'stable', 'decreasing'].includes(trend) ? t(`trends.${trend}`) : trend
}

// Reset selection on every new response: pre-select all recommended items at their recommended quantity.
const applyRecommendations = (data) => {
  items.value = data.items || []
  const next = {}
  for (const item of items.value) {
    next[item.sku] = { selected: true, quantity: item.recommended_quantity }
  }
  selection.value = next
}

const fetchRecommendations = async (budgetValue) => {
  // Race guard: only the response of the latest request may update state,
  // otherwise a slow earlier response could overwrite newer data.
  const requestId = ++requestCounter
  lastRequestedBudget = budgetValue
  try {
    const data = await api.getRestockingRecommendations(budgetValue)
    if (requestId !== requestCounter) return null
    fetchError.value = null
    applyRecommendations(data)
    return data
  } catch (err) {
    if (requestId !== requestCounter) return null
    fetchError.value = t('restocking.loadError')
    console.error('Restocking load error:', err)
    return null
  }
}

const loadInitial = async () => {
  loading.value = true
  error.value = null
  try {
    // budget=0 is only used to learn full_restock_cost (independent of budget).
    const requestId = ++requestCounter
    lastRequestedBudget = 0
    const base = await api.getRestockingRecommendations(0)
    if (requestId !== requestCounter) return
    // Round the max up to a clean multiple of the step; default to 50% of full cost.
    sliderMax.value = Math.ceil((base.full_restock_cost || 0) / SLIDER_STEP) * SLIDER_STEP
    const defaultBudget = Math.min(
      sliderMax.value,
      Math.round((base.full_restock_cost || 0) * 0.5 / SLIDER_STEP) * SLIDER_STEP
    )
    budget.value = defaultBudget
    await fetchRecommendations(defaultBudget)
  } catch (err) {
    error.value = t('restocking.loadError')
    console.error('Restocking load error:', err)
  } finally {
    loading.value = false
  }
}

// Debounce: wait for the slider to settle before calling the API.
watch(budget, (value) => {
  if (loading.value || value === lastRequestedBudget) return
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => fetchRecommendations(value), DEBOUNCE_MS)
})

// Clamp to 1..shortfall: the server rejects quantities outside this range,
// so we coerce odd input (empty, decimals, out of range) instead of showing an error.
const setQuantity = (item, event) => {
  const raw = Math.floor(Number(event.target.value))
  const max = Math.max(1, item.shortfall)
  const clamped = Number.isFinite(raw) ? Math.min(max, Math.max(1, raw)) : 1
  selection.value[item.sku].quantity = clamped
  event.target.value = clamped
}

const selectedRows = computed(() =>
  items.value.filter(item => selection.value[item.sku]?.selected)
)

const selectedTotal = computed(() =>
  selectedRows.value.reduce((sum, item) => sum + selection.value[item.sku].quantity * item.unit_cost, 0)
)

const remaining = computed(() => budget.value - selectedTotal.value)
// Small epsilon avoids floating-point false positives on exact-budget orders.
const overBudget = computed(() => selectedTotal.value > budget.value + 0.005)

const canPlaceOrder = computed(() =>
  selectedRows.value.length > 0 && !overBudget.value && !submitting.value
)

const lineCost = (item) => selection.value[item.sku].quantity * item.unit_cost

const placeOrder = async () => {
  if (!canPlaceOrder.value) return
  submitting.value = true
  submitError.value = null
  placedOrder.value = null
  try {
    // Only sku and quantity are sent; the server prices the order.
    const payload = {
      budget: budget.value,
      items: selectedRows.value.map(item => ({ sku: item.sku, quantity: selection.value[item.sku].quantity }))
    }
    placedOrder.value = await api.placeRestockingOrder(payload)
    selection.value = {}
    await fetchRecommendations(budget.value)
  } catch (err) {
    submitError.value = err.response?.data?.detail || t('restocking.submitError')
    console.error('Restocking submit error:', err)
  } finally {
    submitting.value = false
  }
}

onMounted(loadInitial)
onBeforeUnmount(() => clearTimeout(debounceTimer))
</script>

<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <label class="budget-label" for="budget-slider">
          {{ t('restocking.budget') }}: <strong>{{ formatMoney(budget) }}</strong>
        </label>
        <input
          id="budget-slider"
          v-model.number="budget"
          type="range"
          min="0"
          :max="sliderMax"
          :step="100"
          class="budget-slider"
        />
        <p class="hint">{{ t('restocking.budgetHint') }}</p>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatMoney(budget) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.allocated') }}</div>
          <div class="stat-value">{{ formatMoney(selectedTotal) }}</div>
        </div>
        <div :class="['stat-card', overBudget ? 'danger' : 'success']">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatMoney(remaining) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.itemsSelected') }}</div>
          <div class="stat-value">{{ selectedRows.length }}</div>
        </div>
      </div>

      <div v-if="placedOrder" class="success-message">
        {{ t('restocking.orderPlaced', { orderNumber: placedOrder.order_number, days: placedOrder.lead_time_days }) }}
        <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="submitError" class="error">{{ submitError }}</div>
      <div v-if="fetchError" class="error">{{ fetchError }}</div>

      <div class="card">
        <div class="table-container">
          <p v-if="items.length === 0" class="empty">{{ t('restocking.nothingRecommended') }}</p>
          <table v-else>
            <thead>
              <tr>
                <th>{{ t('restocking.table.select') }}</th>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.onHand') }}</th>
                <th>{{ t('restocking.table.forecast') }}</th>
                <th>{{ t('restocking.table.shortfall') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineCost') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.sku">
                <td>
                  <input
                    v-if="selection[item.sku]"
                    v-model="selection[item.sku].selected"
                    type="checkbox"
                    :aria-label="t('restocking.table.select')"
                  />
                </td>
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>
                  <span :class="['badge', getTrendClass(item.trend)]">{{ trendLabel(item.trend) }}</span>
                </td>
                <td>{{ item.quantity_on_hand.toLocaleString() }}</td>
                <td>{{ item.forecasted_demand.toLocaleString() }}</td>
                <td>{{ item.shortfall.toLocaleString() }}</td>
                <td>
                  <input
                    v-if="selection[item.sku]"
                    type="number"
                    min="1"
                    :max="item.shortfall"
                    step="1"
                    class="qty-input"
                    :value="selection[item.sku].quantity"
                    @change="setQuantity(item, $event)"
                  />
                </td>
                <td>{{ formatMoney(item.unit_cost) }}</td>
                <td>
                  <strong v-if="selection[item.sku]">{{ formatMoney(lineCost(item)) }}</strong>
                </td>
                <td>{{ t('restocking.days', { count: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="order-footer">
          <div :class="['selected-total', { 'over-budget': overBudget }]">
            {{ t('restocking.selectedTotal') }}: <strong>{{ formatMoney(selectedTotal) }}</strong>
            <span v-if="overBudget"> - {{ t('restocking.overBudget') }}</span>
          </div>
          <button class="btn-primary" :disabled="!canPlaceOrder" @click="placeOrder">
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.budget-card {
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-label {
  display: block;
  font-size: 0.938rem;
  color: #0f172a;
  margin-bottom: 0.75rem;
}

.budget-slider {
  width: 100%;
}

.hint {
  margin: 0.5rem 0 0;
  font-size: 0.813rem;
  color: #64748b;
}

.success-message {
  padding: 0.75rem 1rem;
  margin-bottom: 1rem;
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 8px;
  color: #166534;
  font-size: 0.875rem;
}

.success-message a {
  margin-left: 0.5rem;
  font-weight: 500;
  color: #2563eb;
}

.empty {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.qty-input {
  width: 80px;
  padding: 0.25rem 0.5rem;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  font-family: inherit;
}

.order-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  padding: 1rem 1.5rem;
  border-top: 1px solid #e2e8f0;
}

.selected-total {
  color: #0f172a;
  font-size: 0.938rem;
}

.selected-total.over-budget {
  color: #dc2626;
}

.btn-primary {
  padding: 0.625rem 1.25rem;
  background: #0f172a;
  border: 1px solid #0f172a;
  border-radius: 8px;
  font-weight: 500;
  font-size: 0.875rem;
  color: #ffffff;
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-primary:hover:not(:disabled) {
  background: #1e293b;
}

.btn-primary:disabled {
  background: #94a3b8;
  border-color: #94a3b8;
  cursor: not-allowed;
}
</style>
