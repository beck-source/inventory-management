<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="successOrder" class="success-message" role="status">
      {{ t('restocking.success', { orderNumber: successOrder.order_number }) }}
      <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
    </div>
    <div v-if="submitError" class="error" role="alert">{{ submitError }}</div>

    <div class="card">
      <div class="card-header">
        <label class="card-title" for="budget">{{ t('restocking.budget') }}</label>
        <strong class="budget-value">{{ money(budget) }}</strong>
      </div>
      <input
        id="budget"
        v-model.number="budget"
        class="budget-slider"
        type="range"
        min="0"
        :max="maxBudget"
        :step="SLIDER_STEP"
        :disabled="!maxBudget || submitting"
        @change="loadRecommendations"
      />
      <div class="slider-range">
        <span>{{ money(0) }}</span>
        <span>{{ money(maxBudget) }}</span>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.recommendations') }}</h3>
        <button
          type="button"
          class="place-order"
          :disabled="!canPlaceOrder"
          @click="placeOrder"
        >
          {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
        </button>
      </div>

      <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="loadError" class="error">
        {{ loadError }}
        <button type="button" class="retry" @click="retry">{{ t('restocking.retry') }}</button>
      </div>
      <div v-else-if="!items.length" class="loading">{{ t('restocking.empty') }}</div>
      <template v-else>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineCost') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.item_sku">
                <td><strong>{{ item.item_sku }}</strong></td>
                <td>{{ translateProductName(item.item_name) }}</td>
                <td>{{ item.quantity }}</td>
                <td>{{ money(item.unit_cost) }}</td>
                <td>{{ money(item.line_cost) }}</td>
                <td>{{ t('restocking.days', { count: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <dl class="totals">
          <div>
            <dt>{{ t('restocking.totalCost') }}</dt>
            <dd>{{ money(totalCost) }}</dd>
          </div>
          <div>
            <dt>{{ t('restocking.remainingBudget') }}</dt>
            <dd>{{ money(remainingBudget) }}</dd>
          </div>
        </dl>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const { t, currentCurrency, translateProductName } = useI18n()

const budget = ref(0) // slider position, changes while dragging
const quotedBudget = ref(0) // budget that the displayed recommendations belong to
const maxBudget = ref(0)
const items = ref([])
const totalCost = ref(0)
const loading = ref(true)
const loadError = ref(null)
const submitting = ref(false)
const submitError = ref(null)
const successOrder = ref(null)

const SLIDER_STEP = 50

// Only the response to the most recent request may update the view
let latestRequest = 0

const money = (amount) => formatCurrencyWithDecimals(amount, currentCurrency.value, 2)

const remainingBudget = computed(() => quotedBudget.value - totalCost.value)

// While dragging, the slider differs from the quoted budget, so ordering is blocked
const canPlaceOrder = computed(() =>
  items.value.length > 0 &&
  !loading.value &&
  !loadError.value &&
  !submitting.value &&
  // Blocks a duplicate order; moving the slider clears the success state
  !successOrder.value &&
  budget.value === quotedBudget.value
)

const fetchRecommendations = async (amount) => {
  const requestId = ++latestRequest
  loading.value = true
  loadError.value = null
  try {
    const data = await api.getRestockRecommendations(amount)
    if (requestId !== latestRequest) return null
    quotedBudget.value = amount
    maxBudget.value = data.max_budget
    items.value = data.items
    totalCost.value = data.total_cost
    return data
  } catch (err) {
    if (requestId !== latestRequest) return null
    console.error(err)
    items.value = []
    loadError.value = t('restocking.loadError')
    return null
  } finally {
    if (requestId === latestRequest) loading.value = false
  }
}

const loadRecommendations = () => {
  successOrder.value = null
  submitError.value = null
  return fetchRecommendations(budget.value)
}

// max_budget is only known from the API, so ask with 0 first, then default to half of it
const initialize = async () => {
  const data = await fetchRecommendations(0)
  if (!data) return
  // Snap to the slider step so the input does not adjust the value on its own
  budget.value = Math.round(data.max_budget / 2 / SLIDER_STEP) * SLIDER_STEP
  await fetchRecommendations(budget.value)
}

const retry = () => (maxBudget.value ? loadRecommendations() : initialize())

const placeOrder = async () => {
  submitting.value = true
  submitError.value = null
  successOrder.value = null
  try {
    successOrder.value = await api.createRestockOrder(quotedBudget.value)
  } catch (err) {
    console.error(err)
    submitError.value = t('restocking.submitError')
  } finally {
    submitting.value = false
  }
}

onMounted(initialize)
</script>

<style scoped>
.budget-value {
  font-size: 1.5rem;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #2563eb;
  cursor: pointer;
}

.slider-range {
  display: flex;
  justify-content: space-between;
  color: #64748b;
  font-size: 0.813rem;
}

.place-order,
.retry {
  padding: 0.625rem 1.25rem;
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 6px;
  font-weight: 600;
  cursor: pointer;
}

.retry {
  margin-left: 1rem;
  padding: 0.375rem 0.75rem;
}

.place-order:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.totals {
  display: flex;
  justify-content: flex-end;
  gap: 2rem;
  padding-top: 1rem;
  border-top: 1px solid #e2e8f0;
}

.totals dt {
  color: #64748b;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
}

.totals dd {
  color: #0f172a;
  font-size: 1.25rem;
  font-weight: 700;
  text-align: right;
}

.success-message {
  background: #d1fae5;
  border: 1px solid #a7f3d0;
  color: #065f46;
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
  font-size: 0.938rem;
}

.success-message a {
  margin-left: 0.5rem;
  color: #065f46;
  font-weight: 600;
}
</style>
