<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="initialLoading" class="loading">{{ t('common.loading') }}</div>
    <div v-else>
      <div v-if="error" class="error error-with-action" role="alert">
        <span>{{ error }}</span>
        <button type="button" class="retry-btn" :disabled="loading" @click="retry">{{ t('restocking.retry') }}</button>
      </div>

      <div class="card budget-card">
        <div class="budget-controls">
          <label class="budget-label" for="budget-range">{{ t('restocking.budget') }}</label>
          <div class="budget-row">
            <input
              id="budget-range"
              class="budget-slider"
              type="range"
              min="0"
              :max="sliderMax"
              step="100"
              :value="budget"
              :disabled="sliderMax === 0"
              :style="{ '--fill': sliderFill }"
              @input="onBudgetInput($event.target.value)"
            />
            <div class="budget-number">
              <span class="budget-prefix">{{ isJpy ? '\u00a5' : '$' }}</span>
              <input
                type="number"
                min="0"
                :max="budgetInputMax"
                :step="budgetInputStep"
                :value="budgetInputValue"
                :aria-label="isJpy ? t('restocking.budgetInputLabelJpy') : t('restocking.budgetInputLabel')"
                @input="onBudgetNumberInput($event.target.value)"
              />
            </div>
          </div>
          <div class="budget-scale">
            <span>{{ money(0) }}</span>
            <span v-if="isJpy" class="budget-approx">
              {{ t('restocking.approxJpy', { amount: money(budget) }) }}
            </span>
            <span>{{ money(sliderMax) }}</span>
          </div>
        </div>
      </div>

      <div class="summary-cards">
        <div class="summary-card">
          <div class="summary-label">{{ t('restocking.budget') }}</div>
          <div class="summary-value">{{ money(budget) }}</div>
        </div>
        <div class="summary-card">
          <div class="summary-label">{{ t('restocking.plannedSpend') }}</div>
          <div class="summary-value">{{ exactMoney(totalCost) }}</div>
        </div>
        <div class="summary-card">
          <div class="summary-label">{{ t('restocking.remaining') }}</div>
          <div class="summary-value">{{ exactMoney(remainingBudget) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header header-with-action">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ recommendations.length }})</h3>
          <button
            type="button"
            class="place-order-btn"
            :disabled="loading || submitting || !!placedOrder || recommendations.length === 0"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="orderError" class="order-message order-error" role="alert">{{ orderError }}</div>
        <div v-if="staleOrderId" class="order-message order-neutral" role="status">
          {{ t('restocking.orderPlacedStale', { id: staleOrderId }) }}
          <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
        </div>
        <div v-if="placedOrder" class="order-message order-success" role="status">
          <strong>{{ t('restocking.orderPlaced', { id: placedOrder.id }) }}</strong>
          {{ t('restocking.orderDetails', { leadTime: placedOrder.lead_time_days, date: placedDeliveryDate }) }}
          <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
        </div>

        <div v-if="recommendations.length === 0" class="empty-state">
          {{ t('restocking.noRecommendations') }}
        </div>
        <div v-else class="table-container" :class="{ stale: loading }">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.warehouse') }}</th>
                <th class="num">{{ t('restocking.table.onHand') }}</th>
                <th class="num">{{ t('restocking.table.forecast') }}</th>
                <th class="num">{{ t('restocking.table.shortfall') }}</th>
                <th class="num">{{ t('restocking.table.orderQty') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineCost') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in recommendations" :key="row.sku">
                <td>
                  <strong>{{ translateProductName(row.name) }}</strong>
                  <div class="sku">{{ row.sku }}</div>
                </td>
                <td>{{ translateWarehouse(row.warehouse) }}</td>
                <td class="num">{{ row.quantity_on_hand }}</td>
                <td class="num">{{ row.forecasted_demand }}</td>
                <td class="num">{{ row.shortfall }}</td>
                <td class="num">
                  <strong>{{ row.recommended_quantity }}</strong>
                  <div v-if="isPartial(row)" class="partial">
                    <span class="partial-badge">{{ t('restocking.partial') }}</span>
                    {{ t('restocking.unfunded', { count: row.shortfall - row.recommended_quantity }) }}
                  </div>
                </td>
                <td class="num">{{ unitMoney(row.unit_cost) }}</td>
                <td class="num"><strong>{{ exactMoney(row.line_cost) }}</strong></td>
                <td>
                  <span :class="['badge', row.trend]">{{ trendLabel(row.trend) }}</span>
                </td>
                <td class="num">{{ t('restocking.days', { count: row.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div v-if="skipped.length > 0" class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.notFunded') }} ({{ skipped.length }})</h3>
        </div>
        <p class="hint">{{ t('restocking.notFundedHint') }}</p>
        <div class="table-container" :class="{ stale: loading }">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.warehouse') }}</th>
                <th class="num">{{ t('restocking.table.shortfall') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in skipped" :key="row.sku">
                <td>
                  <strong>{{ translateProductName(row.name) }}</strong>
                  <div class="sku">{{ row.sku }}</div>
                </td>
                <td>{{ translateWarehouse(row.warehouse) }}</td>
                <td class="num">{{ row.shortfall }}</td>
                <td class="num">{{ unitMoney(row.unit_cost) }}</td>
                <td>
                  <span :class="['badge', row.trend]">{{ trendLabel(row.trend) }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals, convertAmount } from '../utils/currency'

const STEP = 100
const DEBOUNCE_MS = 300
const JPY_STEP = 10000 // budget input step in yen

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName, translateWarehouse } = useI18n()
    const { selectedLocation, selectedCategory, getCurrentFilters } = useFilters()

    const initialLoading = ref(true)
    const loading = ref(false)
    const error = ref(null)

    const budget = ref(0) // USD
    const sliderMax = ref(0) // USD, rounded up to STEP
    const recommendations = ref([])
    const skipped = ref([])
    const totalCost = ref(0)
    const remainingBudget = ref(0)

    const submitting = ref(false)
    const placedOrder = ref(null)
    const orderError = ref(null)
    const staleOrderId = ref(null)

    let requestCounter = 0
    let lastRequestedBudget = null
    let debounceTimer = null

    const isJpy = computed(() => currentCurrency.value === 'JPY')
    const money = (amount) => formatCurrency(Number(amount) || 0, currentCurrency.value)
    const exactMoney = (amount) => formatCurrencyWithDecimals(Number(amount) || 0, currentCurrency.value, 2)
    const unitMoney = (amount) => formatCurrencyWithDecimals(Number(amount) || 0, currentCurrency.value, 2)

    // The budget is always stored/sent in USD; in JPY locale the number input shows yen
    // and converts back using the rate implied by convertAmount (single source of truth).
    const yenPerUsd = () => convertAmount(1, 'JPY')
    const budgetInputValue = computed(() => (isJpy.value ? convertAmount(budget.value, 'JPY') : budget.value))
    const budgetInputMax = computed(() => (isJpy.value ? convertAmount(sliderMax.value, 'JPY') : sliderMax.value))
    const budgetInputStep = computed(() => (isJpy.value ? JPY_STEP : STEP))

    // Recommendation covers only part of the shortfall (budget ran out mid-item)
    const isPartial = (row) => row.recommended_quantity < row.shortfall

    const sliderFill = computed(() => {
      if (sliderMax.value <= 0) return '0%'
      return `${Math.min(100, (budget.value / sliderMax.value) * 100)}%`
    })

    const trendLabel = (trend) => {
      const key = `trends.${trend}`
      const label = t(key)
      return label === key ? trend : label
    }

    const placedDeliveryDate = computed(() => {
      const raw = placedOrder.value && placedOrder.value.expected_delivery_date
      if (typeof raw !== 'string') return ''
      const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(raw)
      if (!match) return raw
      const date = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]))
      if (isNaN(date.getTime())) return raw
      return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    })

    const requestFilters = () => {
      const f = getCurrentFilters()
      return { warehouse: f.warehouse, category: f.category }
    }

    const clearOrderFeedback = () => {
      placedOrder.value = null
      orderError.value = null
      staleOrderId.value = null
    }

    // useFilters getCurrentFilters() and a given budget -> fetch, ignoring stale responses
    const loadRecommendations = async (requestedBudget) => {
      const requestId = ++requestCounter
      lastRequestedBudget = requestedBudget
      loading.value = true
      try {
        const data = await api.getRestockingRecommendations({ ...requestFilters(), budget: requestedBudget })
        if (requestId !== requestCounter) return
        recommendations.value = data.recommendations || []
        skipped.value = data.skipped || []
        totalCost.value = data.total_cost || 0
        remainingBudget.value = data.remaining_budget || 0
        sliderMax.value = Math.ceil((data.max_budget || 0) / STEP) * STEP
        error.value = null
        return data
      } catch (err) {
        if (requestId !== requestCounter) return
        error.value = t('restocking.loadFailed') + ': ' + err.message
        // Allow retrying the same budget (the budget watcher skips unchanged values)
        lastRequestedBudget = null
        // Drop data from the previous plan so cards, table and summary never disagree
        recommendations.value = []
        skipped.value = []
        totalCost.value = 0
        remainingBudget.value = 0
      } finally {
        if (requestId === requestCounter) {
          loading.value = false
          initialLoading.value = false
        }
      }
    }

    const scheduleLoad = () => {
      clearTimeout(debounceTimer)
      loading.value = true
      debounceTimer = setTimeout(() => loadRecommendations(budget.value), DEBOUNCE_MS)
    }

    const onBudgetInput = (raw) => {
      // An empty/cleared number input yields '' (Number('') === 0); ignore it rather than fetching a 0 budget
      if (raw === '' || raw === null || raw === undefined) return
      let value = Number(raw)
      if (!isFinite(value)) return
      if (value < 0) value = 0
      if (value > sliderMax.value) value = sliderMax.value
      budget.value = value
    }

    const onBudgetNumberInput = (raw) => {
      if (raw === '' || !isFinite(Number(raw))) return
      // Round to cents so the yen -> USD conversion does not store long fractions
      onBudgetInput(isJpy.value ? Math.round((Number(raw) / yenPerUsd()) * 100) / 100 : raw)
    }

    watch(budget, (value) => {
      if (value === lastRequestedBudget) return
      clearOrderFeedback()
      scheduleLoad()
    })

    // Filters change max_budget, so refetch at the current budget; clamp afterwards
    watch([selectedLocation, selectedCategory], async () => {
      clearTimeout(debounceTimer)
      clearOrderFeedback()
      const data = await loadRecommendations(budget.value)
      if (data && budget.value > sliderMax.value) {
        budget.value = sliderMax.value
      }
    })

    const placeOrder = async () => {
      if (loading.value || submitting.value || recommendations.value.length === 0) return
      submitting.value = true
      clearOrderFeedback()
      // Snapshot the plan being ordered; budget/filters may change while the request is in flight
      const filters = requestFilters()
      const submittedBudget = budget.value
      try {
        const order = await api.placeRestockingOrder({
          budget: submittedBudget,
          warehouse: filters.warehouse,
          category: filters.category
        })
        const current = requestFilters()
        const unchanged = budget.value === submittedBudget &&
          current.warehouse === filters.warehouse && current.category === filters.category
        if (unchanged) {
          // Success message disables Place Order until budget/filters change (prevents duplicate submit)
          placedOrder.value = order
        } else {
          // The order exists server-side but the plan on screen is different: show only a neutral
          // notice, and do not lock the button for the new plan.
          staleOrderId.value = order.id
        }
      } catch (err) {
        const detail = err.response && err.response.data && err.response.data.detail
        orderError.value = typeof detail === 'string' ? detail : t('restocking.orderFailed')
      } finally {
        submitting.value = false
      }
    }

    const init = async () => {
      // Probe with budget 0 to learn max_budget, then start at half of it
      const probe = await loadRecommendations(0)
      if (probe && sliderMax.value > 0) {
        const initial = Math.round(sliderMax.value / 2 / STEP) * STEP
        budget.value = initial
        await loadRecommendations(initial)
      }
    }

    // If the probe never succeeded sliderMax is still 0 (slider disabled), so re-run the probe
    const retry = () => (sliderMax.value === 0 ? init() : loadRecommendations(budget.value))

    onMounted(init)

    onBeforeUnmount(() => {
      clearTimeout(debounceTimer)
      requestCounter++ // invalidate in-flight responses
    })

    return {
      t,
      initialLoading,
      loading,
      error,
      budget,
      sliderMax,
      sliderFill,
      recommendations,
      skipped,
      totalCost,
      remainingBudget,
      submitting,
      placedOrder,
      placedDeliveryDate,
      orderError,
      staleOrderId,
      isJpy,
      budgetInputValue,
      budgetInputMax,
      budgetInputStep,
      isPartial,
      exactMoney,
      retry,
      onBudgetNumberInput,
      money,
      unitMoney,
      trendLabel,
      onBudgetInput,
      placeOrder,
      translateProductName,
      translateWarehouse
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-label {
  display: block;
  font-size: 0.875rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 0.75rem;
}

.budget-row {
  display: flex;
  align-items: center;
  gap: 1.5rem;
}

.budget-slider {
  -webkit-appearance: none;
  appearance: none;
  flex: 1;
  height: 6px;
  border-radius: 3px;
  outline: none;
  cursor: pointer;
  background: linear-gradient(to right, #0f172a 0%, #0f172a var(--fill, 0%), #e2e8f0 var(--fill, 0%), #e2e8f0 100%);
}

.budget-slider:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #ffffff;
  border: 2px solid #0f172a;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.2);
}

.budget-slider::-moz-range-thumb {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #ffffff;
  border: 2px solid #0f172a;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.2);
}

.budget-slider::-moz-range-track {
  height: 6px;
  border-radius: 3px;
  background: transparent;
}

.budget-slider:focus-visible::-webkit-slider-thumb {
  box-shadow: 0 0 0 3px rgba(15, 23, 42, 0.25);
}

.budget-slider:focus-visible::-moz-range-thumb {
  box-shadow: 0 0 0 3px rgba(15, 23, 42, 0.25);
}

.budget-number {
  display: flex;
  align-items: center;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 0 0.75rem;
  background: white;
}

.budget-number:focus-within {
  border-color: #0f172a;
}

.budget-prefix {
  color: #64748b;
  margin-right: 0.25rem;
}

.budget-number input {
  width: 110px;
  border: none;
  outline: none;
  padding: 0.5rem 0;
  font-size: 1rem;
  font-weight: 600;
  color: #0f172a;
  background: transparent;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.budget-approx {
  font-weight: 600;
  color: #0f172a;
}

.summary-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.summary-card {
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 1.25rem 1.5rem;
}

.summary-label {
  font-size: 0.813rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.summary-value {
  margin-top: 0.25rem;
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.header-with-action {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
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
  transition: background 0.2s;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #94a3b8;
  cursor: not-allowed;
}

.order-message {
  margin: 0 0 1rem;
  padding: 0.75rem 1rem;
  border-radius: 6px;
  font-size: 0.875rem;
}

.order-message a {
  margin-left: 0.5rem;
  font-weight: 600;
  color: inherit;
  text-decoration: underline;
}

.order-success {
  background: #d1fae5;
  color: #065f46;
}

.order-neutral {
  background: #f1f5f9;
  color: #334155;
}

.partial {
  font-size: 0.75rem;
  font-weight: 400;
  color: #64748b;
}

.partial-badge {
  display: inline-block;
  padding: 0 0.375rem;
  margin-right: 0.25rem;
  border-radius: 4px;
  background: #e2e8f0;
  color: #334155;
  font-weight: 600;
}

.error-with-action {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.retry-btn {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.375rem 1rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
}

.retry-btn:disabled {
  background: #94a3b8;
  cursor: not-allowed;
}

.order-error {
  background: #fecaca;
  color: #991b1b;
}

.empty-state,
.hint {
  color: #64748b;
  font-size: 0.875rem;
  padding: 0.5rem 0 1rem;
  margin: 0;
}

.stale {
  opacity: 0.6;
  transition: opacity 0.2s;
}

th.num,
td.num {
  text-align: right;
  white-space: nowrap;
}

.sku {
  font-size: 0.75rem;
  color: #64748b;
}

@media (max-width: 640px) {
  .budget-row {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
