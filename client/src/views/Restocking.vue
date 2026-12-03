<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error && !recommendation" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="budget-header">
          <label for="restock-budget" class="budget-label">{{ t('restocking.budgetLabel') }}</label>
          <output for="restock-budget" class="budget-value" aria-live="polite">
            {{ formatMoney(budget) }}
          </output>
        </div>
        <input
          id="restock-budget"
          v-model.number="budget"
          type="range"
          class="budget-slider"
          min="0"
          :max="sliderMax"
          :step="BUDGET_STEP"
          :aria-valuemin="0"
          :aria-valuemax="sliderMax"
          :aria-valuenow="budget"
          :aria-valuetext="formatMoney(budget)"
          aria-describedby="restock-budget-hint"
          @input="onBudgetInput"
        />
        <div class="budget-scale">
          <span>{{ formatMoney(0) }}</span>
          <span>{{ formatMoney(sliderMax) }}</span>
        </div>
        <p id="restock-budget-hint" class="budget-hint">
          {{ t('restocking.budgetHint', { amount: formatMoney(recommendation.full_restock_cost) }) }}
        </p>
      </div>

      <div v-if="error" class="error">{{ error }}</div>

      <div class="stats-grid summary-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.summary.budget') }}</div>
          <div class="stat-value">{{ formatMoney(recommendation.budget) }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.summary.recommendedTotal') }}</div>
          <div class="stat-value">{{ formatMoney(recommendation.total_cost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.summary.remainingBudget') }}</div>
          <div class="stat-value">{{ formatMoney(recommendation.remaining_budget) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.summary.items') }}</div>
          <div class="stat-value">{{ items.length }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.summary.leadTime') }}</div>
          <div class="stat-value">
            {{ estimatedLeadTime === null ? '-' : t('restocking.summary.leadTimeDays', { days: estimatedLeadTime }) }}
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">
            {{ t('restocking.recommendations') }} ({{ items.length }})
          </h3>
          <div class="header-actions">
            <span v-if="updating" class="updating" role="status">{{ t('restocking.updating') }}</span>
            <button
              type="button"
              class="btn-primary"
              :disabled="!canPlaceOrder"
              @click="placeOrder"
            >
              {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
            </button>
          </div>
        </div>

        <div v-if="lastOrder" class="confirmation" role="status">
          <div>
            <strong>{{ t('restocking.orderPlaced', { orderNumber: lastOrder.order_number }) }}</strong>
            <span class="confirmation-meta">
              {{ t('restocking.expectedDelivery', { date: formatDate(lastOrder.expected_delivery) }) }}
            </span>
          </div>
          <router-link to="/orders" class="confirmation-link">{{ t('restocking.viewOrders') }}</router-link>
        </div>
        <div v-if="submitError" class="error" role="alert">{{ submitError }}</div>

        <div v-if="items.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container" :class="{ stale: updating }">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.itemName') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.demandGap') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.item_sku">
                <td><strong>{{ item.item_sku }}</strong></td>
                <td>{{ translateProductName(item.item_name) }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td class="num">{{ item.demand_gap }}</td>
                <td class="num">
                  <span v-if="item.quantity < item.demand_gap" class="partial">
                    {{ t('restocking.partialOfGap', { quantity: item.quantity, gap: item.demand_gap }) }}
                  </span>
                  <strong v-else>{{ item.quantity }}</strong>
                </td>
                <td class="num">{{ formatMoney(item.unit_cost) }}</td>
                <td class="num"><strong>{{ formatMoney(item.line_total) }}</strong></td>
                <td class="num">{{ item.lead_time_days }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const DEFAULT_BUDGET = 5000
const BUDGET_STEP = 50
const DEBOUNCE_MS = 250

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

    // Budget is always USD internally; currency conversion is display-only
    const budget = ref(DEFAULT_BUDGET)
    // Unknown until the first response reports full_restock_cost
    const sliderMax = ref(DEFAULT_BUDGET)
    const maxInitialized = ref(false)

    const recommendation = ref(null)
    const loading = ref(true)
    const updating = ref(false)
    const error = ref(null)

    const submitting = ref(false)
    const submitError = ref(null)
    const lastOrder = ref(null)

    let debounceTimer = null
    // Incremented per request; only the response matching the latest id is applied
    let latestRequestId = 0

    const items = computed(() => recommendation.value?.items || [])

    const estimatedLeadTime = computed(() => {
      if (items.value.length === 0) return null
      return Math.max(...items.value.map(item => item.lead_time_days))
    })

    // Block ordering while a newer budget is pending so the POST matches what is shown
    const canPlaceOrder = computed(() => {
      return items.value.length > 0 && !submitting.value && !updating.value
    })

    const formatMoney = (amount) => {
      const value = Number(amount)
      if (!Number.isFinite(value)) return '-'
      return formatCurrencyWithDecimals(value, currentCurrency.value, 2)
    }

    const formatDate = (dateString) => {
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return '-'
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return date.toLocaleDateString(locale, { year: 'numeric', month: 'short', day: 'numeric' })
    }

    const extractErrorDetail = (err, fallback) => {
      const detail = err?.response?.data?.detail
      if (typeof detail === 'string') return detail
      // FastAPI 422 responses return a list of validation errors
      if (Array.isArray(detail)) return detail.map(d => d.msg).filter(Boolean).join('; ') || fallback
      return fallback
    }

    const fetchRecommendations = async (value) => {
      const requestId = ++latestRequestId
      updating.value = true
      try {
        const data = await api.getRestockRecommendations(value)
        // A newer request was issued while this one was in flight; drop the stale result
        if (requestId !== latestRequestId) return

        recommendation.value = data
        error.value = null

        // On first load, size the slider to the full restock cost rounded up to the
        // nearest 100, then clamp the default budget if it exceeds that max
        if (!maxInitialized.value) {
          maxInitialized.value = true
          sliderMax.value = Math.ceil(data.full_restock_cost / 100) * 100
          if (budget.value > sliderMax.value) {
            budget.value = sliderMax.value
            fetchRecommendations(budget.value)
          }
        }
      } catch (err) {
        if (requestId !== latestRequestId) return
        error.value = `${t('restocking.loadError')}: ${extractErrorDetail(err, err.message)}`
        console.error('Failed to load restocking recommendations:', err)
      } finally {
        if (requestId === latestRequestId) {
          updating.value = false
          loading.value = false
        }
      }
    }

    // Debounce requests while the slider is being dragged
    const onBudgetInput = () => {
      submitError.value = null
      updating.value = true
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(() => {
        fetchRecommendations(budget.value)
      }, DEBOUNCE_MS)
    }

    const placeOrder = async () => {
      if (!canPlaceOrder.value) return
      submitting.value = true
      submitError.value = null
      try {
        const payload = {
          budget: recommendation.value.budget,
          items: items.value.map(item => ({ item_sku: item.item_sku, quantity: item.quantity }))
        }
        lastOrder.value = await api.createRestockOrder(payload)
      } catch (err) {
        lastOrder.value = null
        submitError.value = extractErrorDetail(err, t('restocking.orderError'))
        console.error('Failed to place restocking order:', err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(() => fetchRecommendations(budget.value))

    onBeforeUnmount(() => {
      clearTimeout(debounceTimer)
      // Invalidate any in-flight request so it doesn't write after unmount
      latestRequestId++
    })

    return {
      t,
      BUDGET_STEP,
      budget,
      sliderMax,
      recommendation,
      items,
      loading,
      updating,
      error,
      submitting,
      submitError,
      lastOrder,
      estimatedLeadTime,
      canPlaceOrder,
      formatMoney,
      formatDate,
      onBudgetInput,
      placeOrder,
      translateProductName
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: 1.5rem;
}

.budget-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 1rem;
}

.budget-label {
  color: #64748b;
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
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

.budget-slider:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 4px;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  margin-top: 0.375rem;
  font-size: 0.813rem;
  color: #64748b;
}

.budget-hint {
  margin-top: 0.75rem;
  font-size: 0.875rem;
  color: #64748b;
}

.summary-grid {
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.updating {
  font-size: 0.813rem;
  color: #64748b;
}

.btn-primary {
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

.btn-primary:hover:not(:disabled) {
  background: #1d4ed8;
}

.btn-primary:disabled {
  background: #cbd5e1;
  color: #64748b;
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
  margin-bottom: 1rem;
  font-size: 0.938rem;
}

.confirmation-meta {
  margin-left: 0.75rem;
}

.confirmation-link {
  color: #065f46;
  font-weight: 600;
  white-space: nowrap;
}

.empty-state {
  text-align: center;
  padding: 2.5rem 1rem;
  color: #64748b;
  font-size: 0.938rem;
}

.table-container.stale {
  opacity: 0.6;
  transition: opacity 0.15s ease;
}

th.num,
td.num {
  text-align: right;
}

.partial {
  color: #92400e;
  font-weight: 600;
}
</style>
