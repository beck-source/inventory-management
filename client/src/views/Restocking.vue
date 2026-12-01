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
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budgetTitle') }}</h3>
        </div>
        <div class="budget-body">
          <div class="budget-value">{{ money(budget) }}</div>
          <input
            v-model.number="budget"
            type="range"
            min="0"
            :max="maxBudget"
            :step="budgetStep"
            class="budget-slider"
            :aria-label="t('restocking.budgetTitle')"
          />
          <div class="slider-scale">
            <span>{{ money(0) }}</span>
            <span>{{ money(maxBudget) }}</span>
          </div>
          <p class="hint">{{ t('restocking.budgetHint') }}</p>
          <div class="budget-summary">
            <span>{{ t('restocking.budgetUsed') }}: <strong>{{ money(totalCost) }}</strong></span>
            <span>{{ t('restocking.remaining') }}: <strong>{{ money(remainingBudget) }}</strong></span>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommended') }} ({{ items.length }})</h3>
        </div>

        <div v-if="items.length === 0" class="empty">{{ t('restocking.noRecommendations') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.forecast') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.supplier') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.sku">
                <td>
                  <strong>{{ translateProductName(item.name) }}</strong>
                  <div class="sku">{{ item.sku }}</div>
                </td>
                <td><span :class="['badge', item.trend]">{{ item.trend }}</span></td>
                <td class="num">{{ item.forecasted_demand.toLocaleString() }}</td>
                <td class="num">{{ item.quantity.toLocaleString() }}</td>
                <td class="num">{{ money(item.unit_cost, 2) }}</td>
                <td class="num"><strong>{{ money(item.line_total) }}</strong></td>
                <td>{{ item.supplier }}</td>
                <td class="num">{{ t('restocking.days', { count: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="items.length > 0" class="order-footer">
          <div class="order-facts">
            <span>{{ t('restocking.orderTotal') }}: <strong>{{ money(totalCost) }}</strong></span>
            <span>{{ t('restocking.orderLeadTime') }}: <strong>{{ t('restocking.days', { count: leadTimeDays }) }}</strong></span>
          </div>
          <button class="place-order" :disabled="submitting" @click="placeOrder">
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>
      </div>

      <div v-if="successMessage" class="notice success-notice">
        {{ successMessage }}
        <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="submitError" class="notice error-notice">{{ submitError }}</div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const submitting = ref(false)
    const submitError = ref(null)
    const successMessage = ref(null)

    const budget = ref(0)
    const maxBudget = ref(100000)
    const budgetStep = 1000
    const items = ref([])
    const totalCost = ref(0)
    const remainingBudget = ref(0)

    // Budgets are always USD in the API; only the display is converted for JPY
    const money = (amount, decimals = 0) =>
      formatCurrencyWithDecimals(amount, currentCurrency.value, decimals)

    // The order arrives when its slowest item does (same rule the server applies)
    const leadTimeDays = computed(() =>
      items.value.reduce((max, item) => Math.max(max, item.lead_time_days), 0)
    )

    // Only the newest response may update the screen: the slider fires many requests
    // quickly and responses can arrive out of order.
    let requestCounter = 0
    const loadRecommendations = async () => {
      const requestId = ++requestCounter
      try {
        const data = await api.getRestockRecommendations(budget.value)
        if (requestId !== requestCounter) return
        items.value = data.items
        totalCost.value = data.total_cost
        remainingBudget.value = data.remaining_budget
      } catch (err) {
        if (requestId !== requestCounter) return
        error.value = 'Failed to load recommendations: ' + err.message
      }
    }

    // Debounce slider drags so we don't request on every pixel of movement
    let debounceTimer = null
    watch(budget, () => {
      // A new budget makes any previous confirmation or error stale
      successMessage.value = null
      submitError.value = null
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, 200)
    })

    const placeOrder = async () => {
      submitting.value = true
      submitError.value = null
      successMessage.value = null
      try {
        const order = await api.placeRestockOrder({
          // Budget sent so the server can reject an order that exceeds it
          budget: budget.value,
          items: items.value.map(item => ({ sku: item.sku, quantity: item.quantity }))
        })
        successMessage.value = t('restocking.orderPlaced', {
          number: order.order_number,
          days: order.lead_time_days
        })
      } catch (err) {
        const detail = err.response?.data?.detail || err.message
        submitError.value = t('restocking.failed') + detail
      } finally {
        submitting.value = false
      }
    }

    onMounted(async () => {
      try {
        // Budget 0 returns no items but reports full_cost, which sets the slider range
        const data = await api.getRestockRecommendations(0)
        // Round up to the next step so the slider can reach the full cost exactly
        maxBudget.value = Math.ceil(data.full_cost / budgetStep) * budgetStep
        // Start at half so the first view shows a partial recommendation
        budget.value = Math.round(maxBudget.value / 2 / budgetStep) * budgetStep
      } catch (err) {
        error.value = 'Failed to load restocking data: ' + err.message
      } finally {
        loading.value = false
      }
    })

    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      loading,
      error,
      submitting,
      submitError,
      successMessage,
      budget,
      maxBudget,
      budgetStep,
      items,
      totalCost,
      remainingBudget,
      leadTimeDays,
      money,
      placeOrder,
      translateProductName
    }
  }
}
</script>

<style scoped>
.budget-body {
  padding: 0 1.5rem 1.5rem;
}

.budget-value {
  font-size: 2rem;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 0.75rem;
}

.budget-slider {
  width: 100%;
  accent-color: #0f172a;
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: #64748b;
}

.hint {
  margin: 1rem 0 0.75rem;
  font-size: 0.875rem;
  color: #64748b;
}

.budget-summary {
  display: flex;
  gap: 2rem;
  flex-wrap: wrap;
  font-size: 0.938rem;
  color: #64748b;
}

.budget-summary strong {
  color: #0f172a;
}

.num {
  text-align: right;
}

.sku {
  font-size: 0.813rem;
  color: #64748b;
}

.empty {
  padding: 1.5rem;
  color: #64748b;
}

.order-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 1rem;
  padding: 1rem 1.5rem;
  border-top: 1px solid #e2e8f0;
}

.order-facts {
  display: flex;
  gap: 2rem;
  flex-wrap: wrap;
  color: #64748b;
  font-size: 0.938rem;
}

.order-facts strong {
  color: #0f172a;
}

.place-order {
  background: #0f172a;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  padding: 0.625rem 1.5rem;
  font-size: 0.938rem;
  font-weight: 600;
  cursor: pointer;
}

.place-order:hover:not(:disabled) {
  background: #1e293b;
}

.place-order:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.notice {
  margin-top: 1rem;
  padding: 0.75rem 1rem;
  border-radius: 6px;
  font-size: 0.938rem;
}

.success-notice {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
}

.success-notice a {
  margin-left: 0.75rem;
  color: #166534;
  font-weight: 600;
}

.error-notice {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
}
</style>
