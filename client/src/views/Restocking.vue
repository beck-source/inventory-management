<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card">
      <div class="budget-row">
        <label class="budget-label" for="budget-slider">{{ t('restocking.budget') }}</label>
        <div class="budget-value">{{ money(budget) }}</div>
      </div>
      <input
        id="budget-slider"
        v-model.number="budget"
        class="budget-slider"
        type="range"
        :min="BUDGET_MIN"
        :max="BUDGET_MAX"
        :step="BUDGET_STEP"
        :aria-label="t('restocking.budgetAria')"
      />
      <div class="budget-scale">
        <span>{{ money(BUDGET_MIN) }}</span>
        <span>{{ money(BUDGET_MAX) }}</span>
      </div>
    </div>

    <div class="stats-grid">
      <div class="stat-card info">
        <div class="stat-label">{{ t('restocking.summary.itemsSelected') }}</div>
        <div class="stat-value">{{ selectedItems.length }} / {{ items.length }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">{{ t('restocking.summary.totalCost') }}</div>
        <div class="stat-value">{{ money(selectedTotal) }}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">{{ t('restocking.summary.budgetRemaining') }}</div>
        <div class="stat-value">{{ money(budgetRemaining) }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">{{ t('restocking.summary.longestLeadTime') }}</div>
        <div class="stat-value">{{ t('restocking.days', { count: longestLeadTime }) }}</div>
      </div>
    </div>

    <div v-if="orderSuccess" class="alert alert-success" role="status">
      {{ t('restocking.orderSuccess', { orderNumber: orderSuccess.order_number, days: orderSuccess.lead_time_days }) }}
      <router-link to="/orders" class="alert-link">{{ t('restocking.viewOrders') }}</router-link>
    </div>
    <div v-if="orderError" class="alert alert-error" role="alert">{{ orderError }}</div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.recommendedItems') }} ({{ items.length }})</h3>
        <button
          class="place-order-btn"
          type="button"
          :disabled="selectedItems.length === 0 || submitting"
          @click="placeOrder"
        >
          {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
        </button>
      </div>

      <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="error" class="error">{{ error }}</div>
      <div v-else-if="items.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
      <div v-else class="table-container">
        <table class="restocking-table">
          <thead>
            <tr>
              <th class="col-check">
                <input
                  type="checkbox"
                  :checked="allChecked"
                  :aria-label="t('restocking.selectAll')"
                  @change="toggleAll($event.target.checked)"
                />
              </th>
              <th>{{ t('restocking.table.sku') }}</th>
              <th>{{ t('restocking.table.name') }}</th>
              <th>{{ t('restocking.table.warehouse') }}</th>
              <th>{{ t('restocking.table.category') }}</th>
              <th class="num">{{ t('restocking.table.onHand') }}</th>
              <th class="num">{{ t('restocking.table.forecastedDemand') }}</th>
              <th class="num">{{ t('restocking.table.quantity') }}</th>
              <th class="num">{{ t('restocking.table.unitCost') }}</th>
              <th class="num">{{ t('restocking.table.lineTotal') }}</th>
              <th class="num">{{ t('restocking.table.leadTime') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.item_sku" :class="{ unchecked: !checked.has(item.item_sku) }">
              <td class="col-check">
                <input
                  type="checkbox"
                  :checked="checked.has(item.item_sku)"
                  :aria-label="t('restocking.selectItem', { sku: item.item_sku })"
                  @change="toggleItem(item.item_sku, $event.target.checked)"
                />
              </td>
              <td><strong>{{ item.item_sku }}</strong></td>
              <td>{{ translateProductName(item.item_name) }}</td>
              <td>{{ translateWarehouse(item.warehouse) }}</td>
              <td>{{ translateCategory(item.category) }}</td>
              <td class="num">{{ item.quantity_on_hand.toLocaleString() }}</td>
              <td class="num">{{ item.forecasted_demand.toLocaleString() }}</td>
              <td class="num">{{ item.recommended_quantity.toLocaleString() }}</td>
              <td class="num">{{ money(item.unit_cost) }}</td>
              <td class="num"><strong>{{ money(item.line_total) }}</strong></td>
              <td class="num">{{ item.lead_time_days }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrency } from '../utils/currency'

const BUDGET_MIN = 0
const BUDGET_MAX = 500000
const BUDGET_STEP = 5000
const DEBOUNCE_MS = 300

const { t, currentCurrency, translateProductName, translateWarehouse } = useI18n()
// Only warehouse and category apply to restocking; period/status are intentionally ignored.
const { selectedLocation, selectedCategory } = useFilters()

const budget = ref(50000)
const items = ref([])
const checked = ref(new Set()) // SKUs of checked rows
const loading = ref(true)
const error = ref(null)
const submitting = ref(false)
const orderSuccess = ref(null)
const orderError = ref(null)

// Amounts from the API are USD; formatCurrency converts for the JPY locale.
const money = (amount) => formatCurrency(amount, currentCurrency.value)

const translateCategory = (category) => {
  const categoryMap = {
    'Circuit Boards': t('categories.circuitBoards'),
    'Sensors': t('categories.sensors'),
    'Actuators': t('categories.actuators'),
    'Controllers': t('categories.controllers'),
    'Power Supplies': t('categories.powerSupplies')
  }
  return categoryMap[category] || category
}

// Summary figures are derived from CHECKED rows only.
const selectedItems = computed(() => items.value.filter(i => checked.value.has(i.item_sku)))
const selectedTotal = computed(() => selectedItems.value.reduce((sum, i) => sum + i.line_total, 0))
const budgetRemaining = computed(() => budget.value - selectedTotal.value)
const longestLeadTime = computed(() =>
  selectedItems.value.reduce((max, i) => Math.max(max, i.lead_time_days), 0)
)
const allChecked = computed(() => items.value.length > 0 && selectedItems.value.length === items.value.length)

// Replace the Set instead of mutating it so the change is reactive.
const toggleItem = (sku, isChecked) => {
  const next = new Set(checked.value)
  if (isChecked) next.add(sku)
  else next.delete(sku)
  checked.value = next
}
const toggleAll = (isChecked) => {
  checked.value = isChecked ? new Set(items.value.map(i => i.item_sku)) : new Set()
}

// Monotonic request id: a slow earlier response must not overwrite a newer one
// (the slider can fire many requests that resolve out of order).
let requestSeq = 0

const loadRecommendations = async () => {
  const seq = ++requestSeq
  loading.value = true
  error.value = null
  try {
    const data = await api.getRestockingRecommendations(budget.value, {
      warehouse: selectedLocation.value,
      category: selectedCategory.value
    })
    if (seq !== requestSeq) return // stale response
    items.value = data.items
    // Every freshly recommended row starts checked.
    checked.value = new Set(data.items.map(i => i.item_sku))
  } catch (err) {
    if (seq !== requestSeq) return
    items.value = []
    checked.value = new Set()
    error.value = t('restocking.loadFailed') + ': ' + (err.response?.data?.detail || err.message)
    console.error('Restocking load error:', err)
  } finally {
    // Only the latest request controls the loading flag.
    if (seq === requestSeq) loading.value = false
  }
}

// Debounce slider movement so dragging does not fire a request per step.
let debounceTimer = null
watch(budget, () => {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(loadRecommendations, DEBOUNCE_MS)
})

// Filter changes are discrete, so refetch immediately (and supersede any pending debounce).
watch([selectedLocation, selectedCategory], () => {
  clearTimeout(debounceTimer)
  loadRecommendations()
})

const placeOrder = async () => {
  if (selectedItems.value.length === 0 || submitting.value) return
  submitting.value = true
  orderSuccess.value = null
  orderError.value = null
  // Cancel a pending debounced refetch: the order must be priced against the
  // budget the user is looking at, and we refetch right after anyway.
  clearTimeout(debounceTimer)
  try {
    const order = await api.createRestockingOrder({
      budget: budget.value,
      items: selectedItems.value.map(i => ({ item_sku: i.item_sku, quantity: i.recommended_quantity }))
    })
    orderSuccess.value = order
    await loadRecommendations()
  } catch (err) {
    orderError.value = err.response?.data?.detail || t('restocking.orderFailed')
    console.error('Place order error:', err)
  } finally {
    submitting.value = false
  }
}

onMounted(loadRecommendations)
onBeforeUnmount(() => clearTimeout(debounceTimer))
</script>

<style scoped>
.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.budget-label {
  font-size: 0.75rem;
  font-weight: 600;
  color: #475569;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-value {
  font-size: 2rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
}

.budget-slider {
  width: 100%;
  accent-color: #2563eb;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
  color: #64748b;
}

.place-order-btn {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-size: 0.875rem;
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

.alert {
  padding: 0.75rem 1rem;
  border-radius: 8px;
  margin-bottom: 1.25rem;
  font-size: 0.875rem;
  border: 1px solid;
}

.alert-success {
  background: #f0fdf4;
  border-color: #bbf7d0;
  color: #166534;
}

.alert-error {
  background: #fef2f2;
  border-color: #fecaca;
  color: #991b1b;
}

.alert-link {
  margin-left: 0.5rem;
  font-weight: 600;
  color: inherit;
  text-decoration: underline;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
  font-size: 0.875rem;
}

.col-check {
  width: 40px;
}

.num {
  text-align: right;
}

tr.unchecked td {
  color: #94a3b8;
}
</style>
