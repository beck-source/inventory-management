<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.budget') }}</h3>
        <span class="budget-value">{{ formatMoney(budgetAmount) }}</span>
      </div>
      <div class="budget-controls">
        <input
          v-model.number="budget"
          type="range"
          min="0"
          step="50"
          :max="sliderMax"
          class="budget-slider"
          :aria-label="t('restocking.budget')"
        />
        <label class="budget-input-label">
          <span>{{ t('restocking.budgetInput') }}</span>
          <input
            v-model.number="budget"
            type="number"
            min="0"
            step="50"
            class="budget-input"
          />
        </label>
      </div>
      <p v-if="data" class="budget-hint">
        {{ t('restocking.fullRestockHint', { amount: formatMoney(data.full_restock_cost) }) }}
      </p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else-if="data">
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ formatMoney(data.total_cost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ formatMoney(data.remaining_budget) }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.itemsRecommended') }}</div>
          <div class="stat-value">{{ data.items.length }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.longestLeadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { days: longestLeadTime }) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ data.items.length }})</h3>
          <button
            type="button"
            class="place-order-btn"
            :disabled="data.items.length === 0 || submitting || isStale"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="orderError" class="error">{{ orderError }}</div>
        <div v-if="placedOrder" class="success-message">
          {{ t('restocking.orderSuccess', {
            orderNumber: placedOrder.order_number,
            total: formatMoney(placedOrder.total_cost),
            date: formatDate(placedOrder.expected_delivery)
          }) }}
          <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
        </div>

        <div v-if="data.items.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.demand') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in data.items" :key="item.sku">
                <td>
                  <strong>{{ translateProductName(item.name) }}</strong>
                  <div class="sku">{{ item.sku }}</div>
                </td>
                <td>
                  <span :class="['badge', trendClass(item.trend)]">{{ trendLabel(item.trend) }}</span>
                </td>
                <td>{{ item.current_demand.toLocaleString() }} / {{ item.forecasted_demand.toLocaleString() }}</td>
                <td>{{ formatMoney(item.unit_cost, 2) }}</td>
                <td>
                  <strong>{{ item.recommended_qty.toLocaleString() }}</strong>
                  <div v-if="item.recommended_qty < item.shortfall" class="sku">
                    {{ t('restocking.partialQty', { qty: item.recommended_qty, shortfall: item.shortfall }) }}
                  </div>
                </td>
                <td><strong>{{ formatMoney(item.line_total, 2) }}</strong></td>
                <td>{{ t('restocking.days', { days: item.lead_time_days }) }}</td>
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
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

    const budget = ref(2000)
    const data = ref(null)
    const loading = ref(true)
    const error = ref(null)
    const submitting = ref(false)
    const orderError = ref(null)
    const placedOrder = ref(null)

    // The input may be empty or negative while typing; treat as 0 for requests
    const budgetAmount = computed(() => {
      const n = Number(budget.value)
      return Number.isFinite(n) && n > 0 ? n : 0
    })

    // Round full restock cost up to the next 500 so the slider covers every shortfall
    const sliderMax = computed(() => {
      const full = data.value?.full_restock_cost
      return full > 0 ? Math.ceil(full / 500) * 500 : 5000
    })

    // True while the shown recommendations were computed for a different budget
    // (debounce pending or request in flight); ordering then would submit old items.
    const isStale = computed(() => !data.value || data.value.budget !== budgetAmount.value)

    const longestLeadTime = computed(() => {
      const items = data.value?.items || []
      return items.reduce((max, i) => Math.max(max, i.lead_time_days), 0)
    })

    const formatMoney = (amount, decimals = 0) =>
      formatCurrencyWithDecimals(amount, currentCurrency.value, decimals)

    const formatDate = (dateString) => {
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return '-'
      return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    const trendClass = (trend) => ({ increasing: 'danger', stable: 'info', decreasing: 'success' }[trend] || 'info')
    const trendLabel = (trend) => (['increasing', 'stable', 'decreasing'].includes(trend) ? t(`trends.${trend}`) : trend)

    // Sequence id so only the latest request may update state
    let requestId = 0
    const loadRecommendations = async () => {
      const id = ++requestId
      try {
        const result = await api.getRestockRecommendations(budgetAmount.value)
        if (id !== requestId) return
        data.value = result
        error.value = null
      } catch (err) {
        if (id !== requestId) return
        error.value = t('restocking.loadError') + ': ' + (err.response?.data?.detail || err.message)
        console.error('Restock load error:', err)
      } finally {
        if (id === requestId) loading.value = false
      }
    }

    let debounceTimer = null
    watch(budgetAmount, () => {
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, 250)
    })

    const placeOrder = async () => {
      if (isStale.value || data.value.items.length === 0 || submitting.value) return
      submitting.value = true
      orderError.value = null
      placedOrder.value = null
      try {
        placedOrder.value = await api.createRestockOrder({
          budget: data.value.budget,
          items: data.value.items.map(i => ({ sku: i.sku, quantity: i.recommended_qty }))
        })
        await loadRecommendations()
      } catch (err) {
        orderError.value = err.response?.data?.detail || t('restocking.orderError')
        console.error('Restock order error:', err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadRecommendations)
    onBeforeUnmount(() => {
      clearTimeout(debounceTimer)
      requestId++
    })

    return {
      t,
      budget,
      budgetAmount,
      sliderMax,
      isStale,
      data,
      loading,
      error,
      submitting,
      orderError,
      placedOrder,
      longestLeadTime,
      formatMoney,
      formatDate,
      trendClass,
      trendLabel,
      placeOrder,
      translateProductName
    }
  }
}
</script>

<style scoped>
.budget-value {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--text-primary);
}

.budget-controls {
  display: flex;
  align-items: center;
  gap: 1.5rem;
  padding: 0.5rem 0;
}

.budget-slider {
  flex: 1;
  accent-color: #3b82f6;
}

.budget-input-label {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.875rem;
  color: var(--text-muted);
}

.budget-input {
  width: 120px;
  padding: 0.5rem 0.75rem;
  border: 1px solid var(--border);
  border-radius: 6px;
  font-size: 0.875rem;
  color: var(--text-primary);
}

.budget-hint {
  margin: 0.5rem 0 0;
  font-size: 0.813rem;
  color: var(--text-muted);
}

.place-order-btn {
  padding: 0.5rem 1.25rem;
  background: var(--bg-inverse);
  color: var(--text-inverse);
  border: none;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: var(--bg-inverse-hover);
}

.place-order-btn:disabled {
  background: var(--border-strong);
  cursor: not-allowed;
}

.success-message {
  background: var(--success-bg-soft);
  border: 1px solid var(--success-border-alt);
  color: var(--success-deep);
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
  font-size: 0.938rem;
}

.success-message a {
  margin-left: 0.5rem;
  color: var(--success-deep);
  font-weight: 600;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: var(--text-muted);
}

.sku {
  font-size: 0.75rem;
  color: var(--text-muted);
}
</style>
