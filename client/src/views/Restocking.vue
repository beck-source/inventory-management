<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency } from '../utils/currency'

const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

// Slider value is always USD; only the displayed label is converted.
const budget = ref(25000)
const recommendations = ref({ items: [], total_cost: 0, remaining_budget: 0 })
const loading = ref(true)
const error = ref(null)
const submitting = ref(false)
const placeError = ref(null)
const confirmation = ref(null)

let debounceTimer = null
// Incremented per request so responses from superseded requests are ignored
let requestId = 0

const items = computed(() => recommendations.value.items || [])

const money = (amount) => formatCurrency(amount, currentCurrency.value)
const budgetLabel = computed(() => money(budget.value))

const translateCategory = (category) => {
  const map = {
    'Circuit Boards': 'categories.circuitBoards',
    'Sensors': 'categories.sensors',
    'Actuators': 'categories.actuators',
    'Controllers': 'categories.controllers',
    'Power Supplies': 'categories.powerSupplies'
  }
  return map[category] ? t(map[category]) : category
}

const trendClass = (trend) => ['increasing', 'stable', 'decreasing'].includes(trend) ? trend : 'stable'

const formatDate = (dateString) => {
  const date = new Date(dateString)
  if (isNaN(date.getTime())) return dateString
  return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
    year: 'numeric', month: 'short', day: 'numeric'
  })
}

const loadRecommendations = async () => {
  const id = ++requestId
  try {
    loading.value = true
    error.value = null
    const data = await api.getRestockRecommendations(budget.value)
    if (id !== requestId) return
    recommendations.value = data
  } catch (err) {
    if (id !== requestId) return
    error.value = err.response?.data?.detail || t('restocking.loadFailed')
    console.error('Failed to load recommendations:', err)
  } finally {
    if (id === requestId) loading.value = false
  }
}

const onBudgetInput = () => {
  confirmation.value = null
  placeError.value = null
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(loadRecommendations, 300)
}

const placeOrder = async () => {
  if (submitting.value || items.value.length === 0) return
  // Cancel any pending debounced fetch so the order matches what is on screen
  clearTimeout(debounceTimer)
  submitting.value = true
  placeError.value = null
  try {
    const order = await api.placeRestockOrder({
      budget: budget.value,
      items: items.value.map(i => ({ sku: i.sku, quantity: i.quantity }))
    })
    confirmation.value = order
    await loadRecommendations()
  } catch (err) {
    placeError.value = err.response?.data?.detail || t('restocking.placeFailed')
    console.error('Failed to place order:', err)
  } finally {
    submitting.value = false
  }
}

onMounted(loadRecommendations)
onUnmounted(() => clearTimeout(debounceTimer))
</script>

<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card budget-card">
      <div class="budget-row">
        <label for="budget-slider" class="budget-label">{{ t('restocking.budget') }}</label>
        <span class="budget-value">{{ budgetLabel }}</span>
      </div>
      <input
        id="budget-slider"
        v-model.number="budget"
        type="range"
        min="0"
        max="100000"
        step="500"
        class="budget-slider"
        @input="onBudgetInput"
      />
    </div>

    <div v-if="confirmation" class="confirmation" role="status">
      <span>{{ t('restocking.success', { orderNumber: confirmation.order_number, date: formatDate(confirmation.expected_delivery) }) }}</span>
      <router-link to="/orders" class="confirmation-link">{{ t('restocking.viewOrders') }}</router-link>
    </div>
    <div v-if="placeError" class="error">{{ placeError }}</div>

    <div v-if="loading && items.length === 0 && !error" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ money(budget) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.recommendedCost') }}</div>
          <div class="stat-value">{{ money(recommendations.total_cost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ money(recommendations.remaining_budget) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
          <button
            type="button"
            class="primary-button"
            :disabled="items.length === 0 || submitting || loading"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="items.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.category') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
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
                <td>{{ translateCategory(item.category) }}</td>
                <td>
                  <span :class="['badge', trendClass(item.trend)]">{{ t(`trends.${trendClass(item.trend)}`) }}</span>
                </td>
                <td class="num">{{ item.quantity.toLocaleString() }}</td>
                <td class="num">{{ money(item.unit_cost) }}</td>
                <td class="num"><strong>{{ money(item.line_total) }}</strong></td>
                <td class="num">{{ t('restocking.days', { count: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.budget-label {
  color: #64748b;
  font-size: 13px;
  font-weight: 400;
}

.budget-value {
  font-size: 24px;
  font-weight: 600;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}

.budget-slider {
  width: 100%;
  height: 6px;
  accent-color: var(--signal);
  cursor: pointer;
}

.num {
  text-align: right;
}

.primary-button {
  /* Mirrors global .btn-primary */
  height: 36px;
  background: var(--signal);
  color: var(--ink);
  border: 1px solid var(--signal);
  border-radius: var(--radius-control);
  padding: 0 var(--space-4);
  font-family: inherit;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}

.primary-button:hover:not(:disabled) {
  background: var(--signal-strong);
  border-color: var(--signal-strong);
}

.primary-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.confirmation {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  color: #065f46;
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1.25rem;
  font-size: 0.938rem;
}

.confirmation-link {
  color: #2563eb;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
}

.confirmation-link:hover {
  text-decoration: underline;
}

.empty-state {
  text-align: center;
  padding: 2rem;
  color: #64748b;
  font-size: 0.938rem;
}
</style>
