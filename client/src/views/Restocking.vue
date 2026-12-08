<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="initialLoading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="initialError" class="error">{{ initialError }}</div>
    <div v-else>
      <div v-if="successMessage" class="success-message" role="status">{{ successMessage }}</div>
      <div v-if="orderError" class="error" role="alert">{{ orderError }}</div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budget') }}</h3>
          <span class="budget-value">{{ formatCurrency(budget) }}</span>
        </div>
        <input
          v-model.number="budget"
          type="range"
          class="budget-slider"
          min="0"
          :max="maxBudget"
          :step="budgetStep"
          :aria-label="t('restocking.budgetLabel')"
          :disabled="maxBudget === 0"
        />
        <div class="slider-scale">
          <span>{{ formatCurrency(0) }}</span>
          <span>{{ t('restocking.fullRestock') }}: {{ formatCurrency(maxBudget) }}</span>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
          <button
            type="button"
            class="place-order-btn"
            :disabled="items.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
        <div v-else-if="error" class="error">{{ error }}</div>
        <div v-else-if="items.length === 0" class="empty-state">
          {{ maxBudget === 0 ? t('restocking.nothingToRestock') : t('restocking.empty') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.shortfall') }}</th>
                <th class="num">{{ t('restocking.table.recommendedQty') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ trendLabel(item.trend) }}</span>
                </td>
                <td class="num">{{ item.shortfall }}</td>
                <td class="num">{{ item.recommended_quantity }}</td>
                <td class="num">{{ formatCurrency(item.unit_cost) }}</td>
                <td class="num"><strong>{{ formatCurrency(item.line_total) }}</strong></td>
                <td class="num">{{ item.lead_time_days }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="totals">
          <div class="total-row">
            <span>{{ t('restocking.totalCost') }}</span>
            <strong>{{ formatCurrency(totalCost) }}</strong>
          </div>
          <div class="total-row">
            <span>{{ t('restocking.remainingBudget') }}</span>
            <strong>{{ formatCurrency(remainingBudget) }}</strong>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

const DEBOUNCE_MS = 250

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

    const budget = ref(0)
    const maxBudget = ref(0)
    const items = ref([])
    const totalCost = ref(0)
    const remainingBudget = ref(0)

    const initialLoading = ref(true)
    const initialError = ref(null)
    const loading = ref(false)
    const error = ref(null)
    const submitting = ref(false)
    const orderError = ref(null)
    const successMessage = ref(null)

    // Whole-currency slider granularity; coarser for large totals so the thumb stays usable
    const budgetStep = computed(() => (maxBudget.value > 100000 ? 100 : maxBudget.value > 10000 ? 10 : 1))

    const formatCurrency = (value) => {
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return new Intl.NumberFormat(locale, {
        style: 'currency',
        currency: currentCurrency.value,
        maximumFractionDigits: currentCurrency.value === 'JPY' ? 0 : 2
      }).format(value)
    }

    const formatDate = (dateString) => {
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return dateString
      return date.toLocaleDateString(locale, { year: 'numeric', month: 'short', day: 'numeric' })
    }

    const trendLabel = (trend) => {
      const key = `trends.${trend}`
      const label = t(key)
      return label === key ? trend : label
    }

    // Monotonic request id: only the latest request may write state, so a slow
    // response for an older slider position cannot overwrite a newer one.
    let requestId = 0

    const applyRecommendations = (data) => {
      items.value = data.items
      totalCost.value = data.total_cost
      remainingBudget.value = data.remaining_budget
    }

    const loadRecommendations = async () => {
      const myId = ++requestId
      loading.value = true
      error.value = null
      try {
        const data = await api.getRestockingRecommendations(budget.value)
        if (myId !== requestId) return
        applyRecommendations(data)
      } catch (err) {
        if (myId !== requestId) return
        error.value = t('restocking.loadError') + ': ' + err.message
        items.value = []
        totalCost.value = 0
      } finally {
        if (myId === requestId) loading.value = false
      }
    }

    // Debounce slider input so dragging does not fire a request per tick
    let debounceTimer = null
    watch(budget, () => {
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, DEBOUNCE_MS)
    })

    // budget=0 returns no items but reports full_restock_cost, which is the slider maximum
    const loadMaxBudget = async () => {
      initialLoading.value = true
      initialError.value = null
      try {
        const data = await api.getRestockingRecommendations(0)
        maxBudget.value = data.full_restock_cost
        applyRecommendations(data)
      } catch (err) {
        initialError.value = t('restocking.loadError') + ': ' + err.message
      } finally {
        initialLoading.value = false
      }
    }

    const placeOrder = async () => {
      if (items.value.length === 0 || submitting.value) return
      submitting.value = true
      orderError.value = null
      successMessage.value = null
      try {
        // Send only sku + quantity: prices and lead times are recomputed server-side,
        // so the client cannot submit tampered or stale cost data.
        const payload = items.value.map(({ sku, recommended_quantity }) => ({
          sku,
          quantity: recommended_quantity
        }))
        const order = await api.createRestockingOrder(payload)
        successMessage.value = t('restocking.orderSuccess', {
          orderNumber: order.order_number,
          date: formatDate(order.expected_delivery)
        })
        // Reset the slider; the budget watcher refetches the (now empty) recommendations.
        // The button is disabled at budget 0, so this branch always changes the budget.
        // The mock backend does not decrease stock after an order, so the slider
        // maximum is refreshed only to stay in sync with the server.
        budget.value = 0
        const fresh = await api.getRestockingRecommendations(0)
        maxBudget.value = fresh.full_restock_cost
      } catch (err) {
        orderError.value = t('restocking.orderError') + ': ' + (err.response?.data?.detail || err.message)
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadMaxBudget)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      budget,
      maxBudget,
      budgetStep,
      items,
      totalCost,
      remainingBudget,
      initialLoading,
      initialError,
      loading,
      error,
      submitting,
      orderError,
      successMessage,
      formatCurrency,
      trendLabel,
      translateProductName,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-value {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #3b82f6;
  cursor: pointer;
}

.budget-slider:disabled {
  cursor: not-allowed;
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.num {
  text-align: right;
}

.place-order-btn {
  padding: 0.5rem 1rem;
  background: #3b82f6;
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.15s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: #2563eb;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  color: #64748b;
  cursor: not-allowed;
}

.totals {
  margin-top: 1rem;
  padding-top: 0.875rem;
  border-top: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.375rem;
}

.total-row {
  display: flex;
  gap: 1.5rem;
  justify-content: space-between;
  min-width: 280px;
  font-size: 0.938rem;
  color: #475569;
}

.total-row strong {
  color: #0f172a;
}

.empty-state {
  text-align: center;
  padding: 2rem;
  color: #64748b;
  font-size: 0.938rem;
}

.success-message {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
  padding: 1rem;
  border-radius: 8px;
  margin: 0 0 1.25rem;
  font-size: 0.938rem;
}
</style>
