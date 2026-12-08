<template>
  <div class="restocking">
    <div class="page-header">
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="budget-row">
          <label for="budget-slider" class="budget-label">{{ t('restocking.budget') }}</label>
          <span class="budget-value">{{ formatMoney(budget) }}</span>
        </div>
        <input
          id="budget-slider"
          v-model.number="budget"
          class="budget-slider"
          type="range"
          min="0"
          max="500000"
          step="5000"
        />
        <div class="budget-scale">
          <span>{{ formatMoney(0) }}</span>
          <span>{{ formatMoney(500000) }}</span>
        </div>
      </div>

      <div class="stat-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatMoney(budget) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.allocated') }}</div>
          <div class="stat-value">{{ formatMoney(allocated) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatMoney(remaining) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.itemsSelected') }}</div>
          <div class="stat-value">{{ selectedItems.length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.title') }}</h3>
        </div>

        <div v-if="recommendations.length === 0" class="empty-state">
          {{ t('restocking.noRecommendations') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th class="col-check">{{ t('restocking.table.select') }}</th>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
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
              <tr
                v-for="rec in recommendations"
                :key="rec.sku"
                :class="{ 'row-off': !isSelected(rec.sku) }"
              >
                <td class="col-check">
                  <input
                    type="checkbox"
                    :checked="isSelected(rec.sku)"
                    :aria-label="rec.sku"
                    @change="toggle(rec.sku)"
                  />
                </td>
                <td><strong>{{ rec.sku }}</strong></td>
                <td>{{ translateProductName(rec.name) }}</td>
                <td class="num">{{ rec.forecasted }}</td>
                <td class="num">{{ rec.onHand }}</td>
                <td class="num">{{ rec.shortfall }}</td>
                <td class="num"><strong>{{ rec.quantity }}</strong></td>
                <td class="num">{{ formatMoney(rec.unitCost) }}</td>
                <td class="num">{{ formatMoney(rec.lineTotal) }}</td>
                <td class="num">{{ rec.leadTime }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="order-footer">
          <div class="lead-time" v-if="selectedItems.length > 0">
            {{ t('restocking.longestLeadTime', { days: longestLeadTime }) }}
          </div>
          <div class="order-actions">
            <button
              type="button"
              class="btn btn-primary"
              :disabled="selectedItems.length === 0 || submitting"
              @click="placeOrder"
            >
              {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
            </button>
          </div>
        </div>

        <div v-if="successMessage" class="notice notice-success" role="status">{{ successMessage }}</div>
        <div v-if="submitError" class="notice notice-error" role="alert">{{ submitError }}</div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentLocale, currentCurrency, translateProductName } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const budget = ref(250000)
    // SKUs the user has unticked; recommended rows are ticked by default
    const unticked = ref(new Set())
    const submitting = ref(false)
    const successMessage = ref('')
    const submitError = ref('')

    const currencySymbol = computed(() => (currentCurrency.value === 'JPY' ? '¥' : '$'))
    const formatMoney = (value) =>
      `${currencySymbol.value}${Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 })}`

    /*
     * Greedy budget allocation:
     * 1. Only items with a positive shortfall (forecast - on hand) are candidates.
     * 2. Rank by urgency = shortfall / forecasted demand (the share of expected
     *    demand we cannot currently cover), most urgent first.
     * 3. Walk the list with the remaining budget: buy the full shortfall if
     *    affordable; otherwise buy as many units as still fit (floor), if any,
     *    then keep going since a cheaper later item may still fit.
     * This is not globally optimal (it is a knapsack variant) but is predictable
     * and prioritises the items most at risk of stock-out.
     */
    const recommendations = computed(() => {
      const candidates = forecasts.value
        .map((f) => ({
          sku: f.item_sku,
          name: f.item_name,
          forecasted: f.forecasted_demand,
          onHand: f.quantity_on_hand,
          shortfall: f.forecasted_demand - f.quantity_on_hand,
          unitCost: f.unit_cost,
          leadTime: f.lead_time_days
        }))
        .filter((c) => c.shortfall > 0 && c.forecasted > 0)
        .sort((a, b) => b.shortfall / b.forecasted - a.shortfall / a.forecasted)

      let left = budget.value
      const result = []
      for (const c of candidates) {
        if (!(c.unitCost > 0)) continue
        let quantity = 0
        if (c.shortfall * c.unitCost <= left) {
          quantity = c.shortfall
        } else {
          quantity = Math.floor(left / c.unitCost)
        }
        if (quantity <= 0) continue
        const lineTotal = Math.round(quantity * c.unitCost * 100) / 100
        left -= lineTotal
        result.push({ ...c, quantity, lineTotal })
      }
      return result
    })

    // Recommendations change with the budget, so previous manual choices no longer apply
    watch(budget, () => {
      unticked.value = new Set()
    })

    const isSelected = (sku) => !unticked.value.has(sku)
    const toggle = (sku) => {
      const next = new Set(unticked.value)
      if (next.has(sku)) next.delete(sku)
      else next.add(sku)
      unticked.value = next
    }

    const selectedItems = computed(() => recommendations.value.filter((r) => isSelected(r.sku)))
    const allocated = computed(() =>
      Math.round(selectedItems.value.reduce((sum, r) => sum + r.lineTotal, 0) * 100) / 100
    )
    const remaining = computed(() => Math.round((budget.value - allocated.value) * 100) / 100)
    const longestLeadTime = computed(() =>
      selectedItems.value.reduce((max, r) => Math.max(max, r.leadTime), 0)
    )

    const formatDate = (value) => {
      const d = new Date(value)
      if (isNaN(d.getTime())) return value
      return d.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    const loadForecasts = async () => {
      try {
        loading.value = true
        error.value = null
        forecasts.value = await api.getDemandForecasts()
      } catch (err) {
        error.value = 'Failed to load demand forecasts: ' + err.message
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (selectedItems.value.length === 0 || submitting.value) return
      submitting.value = true
      successMessage.value = ''
      submitError.value = ''
      try {
        const order = await api.createRestockOrder({
          items: selectedItems.value.map((r) => ({
            sku: r.sku,
            name: r.name,
            quantity: r.quantity,
            unit_cost: r.unitCost
          })),
          budget: budget.value
        })
        successMessage.value = t('restocking.success', {
          orderNumber: order.order_number,
          date: formatDate(order.expected_delivery)
        })
        unticked.value = new Set()
        // Refetch quietly (no full-page loading state) so the success message stays visible
        try {
          forecasts.value = await api.getDemandForecasts()
        } catch (refetchErr) {
          console.error('Refetch failed', refetchErr)
        }
      } catch (err) {
        const detail = err.response?.data?.detail
        submitError.value = typeof detail === 'string' ? detail : t('restocking.error')
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadForecasts)

    return {
      t,
      loading,
      error,
      budget,
      recommendations,
      selectedItems,
      allocated,
      remaining,
      longestLeadTime,
      submitting,
      successMessage,
      submitError,
      formatMoney,
      isSelected,
      toggle,
      placeOrder,
      translateProductName
    }
  }
}
</script>

<style scoped>
.budget-card {
  margin-bottom: var(--space-5);
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: var(--space-3);
}

.budget-label {
  color: var(--color-text-muted);
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-value {
  color: var(--color-text);
  font-size: 1.5rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.budget-slider {
  width: 100%;
  height: 6px;
  appearance: none;
  -webkit-appearance: none;
  background: var(--color-border);
  border-radius: 999px;
  outline: none;
  cursor: pointer;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--color-accent);
  border: 2px solid var(--color-surface);
  box-shadow: var(--shadow-md);
}

.budget-slider::-moz-range-thumb {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--color-accent);
  border: 2px solid var(--color-surface);
  box-shadow: var(--shadow-md);
}

.budget-slider:focus-visible {
  box-shadow: var(--focus-ring);
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  margin-top: var(--space-2);
  color: var(--color-text-muted);
  font-size: 0.75rem;
}

/* Checkbox column stays centered; it is the one non-numeric exception */
.col-check {
  width: 70px;
  text-align: center;
}

/* Dimmed unticked rows; the checkbox cell stays fully opaque so it remains easy to re-tick */
.row-off td {
  opacity: 0.5;
}

.row-off td.col-check {
  opacity: 1;
}

.empty-state {
  padding: var(--space-6);
  text-align: center;
  color: var(--color-text-muted);
}

.order-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-4);
  padding-top: var(--space-4);
  border-top: 1px solid var(--color-border);
}

.lead-time {
  color: var(--color-text-secondary);
  font-size: 0.875rem;
  font-weight: 500;
}

.order-actions {
  margin-left: auto;
}

.notice {
  margin-top: var(--space-4);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-sm);
  font-size: 0.875rem;
  font-weight: 500;
}

.notice-success {
  background: var(--color-success-bg);
  color: var(--color-success-text);
  border: 1px solid var(--color-success);
}

.notice-error {
  background: var(--color-danger-bg);
  color: var(--color-danger-text);
  border: 1px solid var(--color-danger);
}
</style>
