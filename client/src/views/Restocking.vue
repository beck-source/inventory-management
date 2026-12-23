<template>
  <div class="restocking">
    <PageHeader :title="t('restocking.title')" :description="t('restocking.description')" />

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="loadError" class="error">{{ t('restocking.loadError', { message: loadError }) }}</div>
    <div v-else>
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budget') }}</h3>
        </div>
        <div class="budget-row">
          <input
            v-model.number="budget"
            type="range"
            class="budget-slider"
            min="0"
            :max="maxBudget"
            :step="BUDGET_STEP"
            :aria-label="t('restocking.budget')"
          />
          <span class="budget-value">{{ formatMoney(budget, 0) }}</span>
        </div>
        <div class="budget-summary">
          <span>{{ t('restocking.budgetUsed') }}: <strong>{{ formatMoney(budgetUsed) }}</strong></span>
          <span>{{ t('restocking.budgetRemaining') }}: <strong>{{ formatMoney(budgetRemaining) }}</strong></span>
        </div>
      </div>

      <div v-if="placedOrder" class="success-banner">
        <span>
          {{ t('restocking.orderPlaced', { orderNumber: placedOrder.order_number, date: formatDate(placedOrder.expected_delivery) }) }}
        </span>
        <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="submitError" class="error">{{ t('restocking.submitError', { message: submitError }) }}</div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommended') }} ({{ recommendedLines.length }})</h3>
          <button
            type="button"
            class="place-order-button"
            :disabled="recommendedLines.length === 0 || submitting || placedOrder !== null"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="recommendedLines.length === 0" class="empty-state">
          {{ t('restocking.noRecommendations') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.units') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="line in recommendedLines" :key="line.sku">
                <td>{{ translateProductName(line.name) }}</td>
                <td><strong>{{ line.sku }}</strong></td>
                <td>
                  <span :class="['badge', line.trend]">{{ t(`trends.${line.trend}`) }}</span>
                </td>
                <td>{{ line.quantity.toLocaleString() }}</td>
                <td>{{ formatMoney(line.unitCost) }}</td>
                <td><strong>{{ formatMoney(line.lineTotal) }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="units-hint">{{ t('restocking.unitsHint') }}</p>
      </div>
    </div>
  </div>
</template>

<script>
import PageHeader from '../components/PageHeader.vue'
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const BUDGET_STEP = 50

export default {
  name: 'Restocking',
  components: {
    PageHeader
  },
  setup() {
    const { t, currentLocale, currentCurrency, translateProductName } = useI18n()

    const loading = ref(true)
    const loadError = ref(null)
    const forecasts = ref([])
    const budget = ref(0)
    const submitting = ref(false)
    const submitError = ref(null)
    const placedOrder = ref(null)

    // Only items with rising demand qualify; units needed is the demand increase.
    // Ranked by percentage (not absolute) increase so the fastest-growing items are funded first.
    const candidates = computed(() => {
      return forecasts.value
        .filter(f => f.trend === 'increasing' && f.forecasted_demand > f.current_demand)
        .map(f => {
          const units = f.forecasted_demand - f.current_demand
          return { ...f, units, increase: units / f.current_demand }
        })
        .sort((a, b) => b.increase - a.increase)
    })

    // Slider ceiling: cost of every candidate at full units, rounded up to the next step.
    // Money math is done in integer cents to avoid floating point errors.
    const maxBudget = computed(() => {
      const totalCents = candidates.value.reduce(
        (sum, c) => sum + c.units * Math.round(c.unit_cost * 100),
        0
      )
      return Math.ceil(totalCents / (BUDGET_STEP * 100)) * BUDGET_STEP
    })

    // Greedy fill in rank order: each item takes as many units as still fit (possibly a
    // partial quantity). An item with no affordable unit is skipped, not a stopping point,
    // so cheaper lower-ranked items can still use the leftover budget.
    const recommendedLines = computed(() => {
      let remainingCents = budget.value * 100
      const lines = []
      for (const c of candidates.value) {
        const costCents = Math.round(c.unit_cost * 100)
        const quantity = Math.min(c.units, Math.floor(remainingCents / costCents))
        if (quantity > 0) {
          remainingCents -= quantity * costCents
          lines.push({
            sku: c.item_sku,
            name: c.item_name,
            trend: c.trend,
            quantity,
            unitCost: c.unit_cost,
            lineTotal: (quantity * costCents) / 100
          })
        }
      }
      return lines
    })

    const budgetUsed = computed(() => {
      return recommendedLines.value.reduce((sum, l) => sum + Math.round(l.lineTotal * 100), 0) / 100
    })

    const budgetRemaining = computed(() => budget.value - budgetUsed.value)

    const formatMoney = (amount, decimals = 2) => {
      return formatCurrencyWithDecimals(amount, currentCurrency.value, decimals)
    }

    const formatDate = (dateString) => {
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      // A date-only string is parsed as UTC, which shows the previous day west of UTC
      return new Date(`${dateString}T00:00:00`).toLocaleDateString(locale, {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    const loadForecasts = async () => {
      try {
        loading.value = true
        loadError.value = null
        forecasts.value = await api.getDemandForecasts()
        budget.value = maxBudget.value
      } catch (err) {
        loadError.value = err.message
      } finally {
        loading.value = false
      }
    }

    // Changing the budget changes the lines, so a previous success no longer describes
    // what would be ordered. Clearing it re-enables "Place Order" for a new order.
    watch(budget, () => {
      placedOrder.value = null
    })

    // Guard against double submits: the button is disabled while a request is in flight
    // and after success (placedOrder set), so a repeated click cannot create a duplicate.
    const placeOrder = async () => {
      if (submitting.value || placedOrder.value !== null) return
      try {
        submitting.value = true
        submitError.value = null
        placedOrder.value = null
        placedOrder.value = await api.createRestockingOrder(
          recommendedLines.value.map(l => ({ sku: l.sku, quantity: l.quantity }))
        )
      } catch (err) {
        submitError.value = err.response?.data?.detail || err.message
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadForecasts)

    return {
      t,
      translateProductName,
      BUDGET_STEP,
      loading,
      loadError,
      budget,
      maxBudget,
      budgetUsed,
      budgetRemaining,
      recommendedLines,
      submitting,
      submitError,
      placedOrder,
      placeOrder,
      formatMoney,
      formatDate
    }
  }
}
</script>

<style scoped>
.budget-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-4);
}

.budget-slider {
  flex: 1;
  min-width: 160px;
  accent-color: #2563eb;
  cursor: pointer;
}

.budget-value {
  min-width: 140px;
  text-align: right;
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-summary {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-6);
  margin-top: var(--space-3);
  color: #64748b;
  font-size: 0.875rem;
}

.budget-summary strong {
  color: #0f172a;
}

.place-order-button {
  padding: var(--space-3) var(--space-4);
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 6px;
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
}

.place-order-button:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-button:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.success-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-4);
  background: #d1fae5;
  border: 1px solid #a7f3d0;
  color: #065f46;
  padding: var(--space-4);
  border-radius: 8px;
  margin-bottom: var(--space-4);
  font-size: 0.938rem;
}

.success-banner a {
  color: #065f46;
  font-weight: 600;
}

.empty-state {
  text-align: center;
  padding: var(--space-6);
  color: #64748b;
  font-size: 0.938rem;
}

.units-hint {
  margin-top: var(--space-3);
  color: #64748b;
  font-size: 0.813rem;
}
</style>
