<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.budget') }}</h3>
      </div>
      <div class="budget-body">
        <div class="budget-value">{{ money(budget) }}</div>
        <input
          v-model.number="budget"
          type="range"
          class="budget-slider"
          :min="0"
          :max="100000"
          :step="500"
          :aria-label="t('restocking.budgetSlider')"
        />
        <div class="budget-scale">
          <span>{{ money(0) }}</span>
          <span>{{ money(100000) }}</span>
        </div>
      </div>
    </div>

    <div v-if="error" class="error">{{ error }}</div>

    <div class="stats-grid">
      <div class="stat-card info">
        <div class="stat-label">{{ t('restocking.totalCost') }}</div>
        <div class="stat-value">{{ money(totalCost) }}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
        <div class="stat-value">{{ money(remainingBudget) }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">{{ t('restocking.longestLeadTime') }}</div>
        <div class="stat-value">{{ t('orders.leadTimeDays', { days: maxLeadTime }) }}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-header header-row">
        <h3 class="card-title">{{ t('restocking.recommendedItems') }} ({{ items.length }})</h3>
        <button
          type="button"
          class="place-order-btn"
          :disabled="!canPlaceOrder"
          @click="placeOrder"
        >
          {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
        </button>
      </div>

      <div v-if="successMessage" class="notice notice-success" role="status">{{ successMessage }}</div>
      <div v-if="orderError" class="notice notice-error" role="alert">{{ orderError }}</div>

      <div v-if="loading && items.length === 0" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="!loading && items.length === 0 && !error" class="empty-state">
        {{ t('restocking.noRecommendations') }}
      </div>
      <div v-else-if="items.length > 0" :class="['table-container', { stale: loading }]">
        <table>
          <thead>
            <tr>
              <th>{{ t('restocking.table.sku') }}</th>
              <th>{{ t('restocking.table.name') }}</th>
              <th>{{ t('restocking.table.trend') }}</th>
              <th>{{ t('restocking.table.quantity') }}</th>
              <th>{{ t('restocking.table.unitCost') }}</th>
              <th>{{ t('restocking.table.lineTotal') }}</th>
              <th>{{ t('restocking.table.leadTime') }}</th>
              <th>{{ t('restocking.table.supplier') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.sku">
              <td><strong>{{ item.sku }}</strong></td>
              <td>{{ translateProductName(item.name) }}</td>
              <td>
                <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
              </td>
              <td>{{ item.quantity }}</td>
              <td>{{ money(item.unit_cost, 2) }}</td>
              <td><strong>{{ money(item.line_total, 2) }}</strong></td>
              <td>{{ t('orders.leadTimeDays', { days: item.lead_time_days }) }}</td>
              <td>{{ item.supplier }}</td>
            </tr>
          </tbody>
        </table>
      </div>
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

    // Budget is always held in USD; only the display is converted per locale.
    const budget = ref(10000)
    const items = ref([])
    const totalCost = ref(0)
    const remainingBudget = ref(0)
    const maxLeadTime = ref(0)
    const loading = ref(false)
    const error = ref(null)
    const submitting = ref(false)
    const successMessage = ref('')
    const orderError = ref('')

    const money = (amount, decimals = 0) =>
      formatCurrencyWithDecimals(amount, currentCurrency.value, decimals)

    // Monotonic request id: responses from superseded requests are discarded.
    let requestId = 0
    let debounceTimer = null

    const loadRecommendations = async () => {
      const myId = ++requestId
      loading.value = true
      error.value = null
      try {
        const data = await api.getRestockRecommendations(budget.value)
        if (myId !== requestId) return
        items.value = data.items
        totalCost.value = data.total_cost
        remainingBudget.value = data.remaining_budget
        maxLeadTime.value = data.max_lead_time_days
      } catch (err) {
        if (myId !== requestId) return
        error.value = t('restocking.loadFailed')
        items.value = []
        totalCost.value = 0
        remainingBudget.value = budget.value
        maxLeadTime.value = 0
        console.error('Failed to load recommendations:', err)
      } finally {
        if (myId === requestId) loading.value = false
      }
    }

    // Debounce slider drags so we don't fire a request per step.
    watch(budget, () => {
      // Mark loading immediately so Place Order can't submit stale items during the debounce window.
      loading.value = true
      // Invalidate any in-flight request so its stale result can't re-enable Place Order
      requestId++
      successMessage.value = ''
      orderError.value = ''
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, 250)
    })

    const canPlaceOrder = computed(() =>
      items.value.length > 0 && !submitting.value && !loading.value
    )

    const placeOrder = async () => {
      if (!canPlaceOrder.value) return
      submitting.value = true
      successMessage.value = ''
      orderError.value = ''
      try {
        const order = await api.submitRestockOrder({
          items: items.value.map(i => ({ sku: i.sku, quantity: i.quantity })),
          budget: budget.value
        })
        successMessage.value = t('restocking.orderPlaced', {
          number: order.order_number,
          days: order.lead_time_days
        })
        await loadRecommendations()
      } catch (err) {
        orderError.value = err.response?.data?.detail || t('restocking.orderFailed')
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadRecommendations)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t, budget, items, totalCost, remainingBudget, maxLeadTime, loading, error,
      submitting, successMessage, orderError, canPlaceOrder, placeOrder, money,
      translateProductName
    }
  }
}
</script>

<style scoped>
.budget-body {
  padding: 0.5rem 1.5rem 1.5rem;
}

.budget-value {
  font-size: 2rem;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 1rem;
}

.budget-slider {
  width: 100%;
  height: 6px;
  cursor: pointer;
  accent-color: #0f172a;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.place-order-btn {
  background: #0f172a;
  color: white;
  border: 1px solid #0f172a;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #e2e8f0;
  border-color: #e2e8f0;
  color: #64748b;
  cursor: not-allowed;
}

.notice {
  margin: 0 1.5rem 1rem;
  padding: 0.75rem 1rem;
  border-radius: 6px;
  font-size: 0.875rem;
}

.notice-success {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
}

.notice-error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

/* Dim the table while a refresh is in flight */
.stale {
  opacity: 0.6;
}
</style>
