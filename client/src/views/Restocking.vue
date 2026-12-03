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
        <div class="budget-row">
          <label for="budget-slider" class="stat-label">{{ t('restocking.budget') }}</label>
          <span class="budget-value">{{ money(budget) }}</span>
        </div>
        <input
          id="budget-slider"
          v-model.number="budget"
          class="budget-slider"
          type="range"
          min="0"
          step="500"
          :max="maxBudget"
        />
        <div class="budget-scale">
          <span>{{ money(0) }}</span>
          <span class="hint">{{ t('restocking.budgetHint') }}</span>
          <span>{{ money(maxBudget) }}</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.totalAllocated') }}</div>
          <div class="stat-value">{{ money(totalCost) }}</div>
        </div>
        <div class="stat-card" :class="remaining < 0 ? 'danger' : 'success'">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ money(remaining) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ recommendations.length }})</h3>
        </div>

        <div v-if="candidates.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.itemName') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.forecastedDemand') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
                <th>{{ t('restocking.table.reason') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="rec in recommendations" :key="rec.item_sku">
                <td><strong>{{ rec.item_sku }}</strong></td>
                <td>{{ rec.item_name }}</td>
                <td>
                  <span :class="['badge', rec.trend]">{{ t(`trends.${rec.trend}`) }}</span>
                </td>
                <td>{{ rec.forecasted_demand }}</td>
                <td>{{ money(rec.unit_cost) }}</td>
                <td>
                  <input
                    class="qty-input"
                    type="number"
                    min="0"
                    step="1"
                    :value="qtyFor(rec)"
                    @input="setQty(rec.item_sku, $event.target.value)"
                  />
                </td>
                <td>{{ money(qtyFor(rec) * rec.unit_cost) }}</td>
                <td>{{ rec.lead_time_days }}</td>
                <td class="reason">{{ reasonText(rec) }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="candidates.length > 0" class="order-footer">
          <div v-if="overBudget" class="error inline-warning">{{ t('restocking.overBudget') }}</div>
          <div v-if="submitError" class="error inline-warning">{{ submitError }}</div>
          <button
            class="place-order-btn"
            type="button"
            :disabled="submitting || totalCost === 0 || overBudget"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>
      </div>

      <div v-if="placedOrder" class="card success-panel">
        <h3 class="card-title">{{ t('restocking.success.title') }}</h3>
        <dl class="success-grid">
          <div>
            <dt>{{ t('restocking.success.orderNumber') }}</dt>
            <dd>{{ placedOrder.order_number }}</dd>
          </div>
          <div>
            <dt>{{ t('restocking.success.total') }}</dt>
            <dd>{{ money(placedOrder.total_cost) }}</dd>
          </div>
          <div>
            <dt>{{ t('restocking.success.leadTime') }}</dt>
            <dd>{{ t('restocking.days', { count: placedOrder.lead_time_days }) }}</dd>
          </div>
        </dl>
        <router-link to="/orders" class="orders-link">{{ t('restocking.success.viewOrders') }}</router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrency } from '../utils/currency'

const { t, currentCurrency } = useI18n()
const { selectedLocation, selectedCategory, getCurrentFilters } = useFilters()

// Added to growth % for items at/below reorder point so genuinely low stock
// outranks items that merely have high forecast growth.
const REORDER_BONUS = 0.5
const BUDGET_STEP = 500
const DEFAULT_BUDGET_RATIO = 0.4

const loading = ref(true)
const error = ref(null)
const forecasts = ref([])
const inventoryItems = ref([])
const budget = ref(0)
const edited = ref({})
const submitting = ref(false)
const submitError = ref(null)
const placedOrder = ref(null)
let budgetInitialised = false

const money = (amount) => formatCurrency(amount, currentCurrency.value)

// Items that need stock at all, ignoring budget. Drives slider max and priority order.
const candidates = computed(() => {
  const bySku = new Map(inventoryItems.value.map(i => [i.sku, i]))
  const list = []
  for (const f of forecasts.value) {
    const inv = bySku.get(f.item_sku)
    // Only subtract stock when we know it; unmatched SKUs are treated as zero on hand.
    const needed = f.forecasted_demand - (inv ? inv.quantity_on_hand : 0)
    if (needed <= 0) continue
    const growth = f.current_demand > 0 ? (f.forecasted_demand - f.current_demand) / f.current_demand : 0
    const lowStock = !!inv && inv.quantity_on_hand <= inv.reorder_point
    list.push({ ...f, needed, growth, lowStock, priority: growth + (lowStock ? REORDER_BONUS : 0) })
  }
  // Decreasing-trend items always rank after everything else, then by priority.
  return list.sort((a, b) => {
    const da = a.trend === 'decreasing' ? 1 : 0
    const db = b.trend === 'decreasing' ? 1 : 0
    return da - db || b.priority - a.priority
  })
})

const maxBudget = computed(() => {
  const full = candidates.value.reduce((s, c) => s + c.needed * c.unit_cost, 0)
  return Math.max(BUDGET_STEP, Math.ceil(full / BUDGET_STEP) * BUDGET_STEP)
})

// Greedy fill in priority order: full quantity if affordable, otherwise as many units as
// the remaining budget buys, so high-priority items never get skipped for lack of exact fit.
const recommendations = computed(() => {
  let remainingBudget = budget.value
  const result = []
  for (const c of candidates.value) {
    let qty = c.needed
    let partial = false
    if (qty * c.unit_cost > remainingBudget) {
      qty = Math.floor(remainingBudget / c.unit_cost)
      partial = true
    }
    if (qty <= 0) continue
    remainingBudget -= qty * c.unit_cost
    result.push({ ...c, item_sku: c.item_sku, quantity: qty, partial })
  }
  return result
})

const qtyFor = (rec) => edited.value[rec.item_sku] ?? rec.quantity

const setQty = (sku, raw) => {
  const n = Math.floor(Number(raw))
  edited.value = { ...edited.value, [sku]: Number.isFinite(n) && n > 0 ? n : 0 }
}

const totalCost = computed(() =>
  recommendations.value.reduce((s, r) => s + qtyFor(r) * r.unit_cost, 0)
)
const remaining = computed(() => budget.value - totalCost.value)
const overBudget = computed(() => totalCost.value > budget.value)

const reasonText = (rec) => {
  const parts = []
  if (rec.trend === 'decreasing') parts.push(t('restocking.reason.declining'))
  else parts.push(t('restocking.reason.growth', { percent: (rec.growth * 100).toFixed(1) }))
  if (rec.lowStock) parts.push(t('restocking.reason.belowReorder'))
  if (rec.partial) parts.push(t('restocking.reason.partial'))
  return parts.join('; ')
}

const loadData = async () => {
  try {
    loading.value = true
    error.value = null
    const filters = getCurrentFilters()
    const [forecastData, inventoryData] = await Promise.all([
      api.getDemandForecasts(),
      api.getInventory({ warehouse: filters.warehouse, category: filters.category })
    ])
    forecasts.value = forecastData
    inventoryItems.value = inventoryData
    if (!budgetInitialised) {
      budget.value = Math.round((maxBudget.value * DEFAULT_BUDGET_RATIO) / BUDGET_STEP) * BUDGET_STEP
      budgetInitialised = true
    } else if (budget.value > maxBudget.value) {
      budget.value = maxBudget.value
    }
  } catch (err) {
    error.value = t('restocking.loadFailed') + ': ' + err.message
  } finally {
    loading.value = false
  }
}

// Edits are tied to a specific recommendation set; a new budget or filter recomputes
// the set, so stale overrides would point at different quantities and are discarded.
watch([budget, selectedLocation, selectedCategory], () => {
  edited.value = {}
})

watch([selectedLocation, selectedCategory], loadData)

const placeOrder = async () => {
  submitError.value = null
  placedOrder.value = null
  const items = recommendations.value
    .map(r => ({ item_sku: r.item_sku, quantity: qtyFor(r) }))
    .filter(i => i.quantity > 0)
  if (items.length === 0 || overBudget.value) return
  try {
    submitting.value = true
    placedOrder.value = await api.createRestockOrder({ items, budget: budget.value })
  } catch (err) {
    submitError.value = err.response?.data?.detail
      ? (typeof err.response.data.detail === 'string' ? err.response.data.detail : t('restocking.failed'))
      : t('restocking.failed') + ': ' + err.message
  } finally {
    submitting.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.budget-card {
  padding: 1.25rem;
  margin-bottom: 1.5rem;
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.budget-row .stat-label {
  margin-bottom: 0;
}

.budget-value {
  font-size: 1.75rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #3b82f6;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  font-size: 0.813rem;
  color: #64748b;
}

.hint {
  font-style: italic;
}

.qty-input {
  width: 90px;
  padding: 0.375rem 0.5rem;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  color: #0f172a;
  font-size: 0.875rem;
}

.reason {
  color: #64748b;
  font-size: 0.813rem;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.order-footer {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.75rem;
  padding: 1rem 1.25rem;
  border-top: 1px solid #e2e8f0;
}

.inline-warning {
  margin: 0;
  align-self: stretch;
}

.place-order-btn {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 8px;
  padding: 0.625rem 1.5rem;
  font-size: 0.938rem;
  font-weight: 600;
  cursor: pointer;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.success-panel {
  margin-top: 1.5rem;
  padding: 1.25rem;
  border-left: 4px solid #10b981;
}

.success-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 1rem;
  margin: 1rem 0;
}

.success-grid dt {
  font-size: 0.813rem;
  color: #64748b;
  text-transform: uppercase;
}

.success-grid dd {
  margin: 0.25rem 0 0;
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
}

.orders-link {
  color: #3b82f6;
  font-weight: 600;
  text-decoration: none;
}

.orders-link:hover {
  text-decoration: underline;
}
</style>
