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
        <div class="budget-header">
          <label for="budget-slider" class="budget-label">{{ t('restocking.budgetLabel') }}</label>
          <div class="budget-value">{{ formatMoney(budget) }}</div>
        </div>
        <input
          id="budget-slider"
          v-model.number="budget"
          class="budget-slider"
          type="range"
          min="0"
          max="100000"
          step="1000"
        />
        <div class="budget-hint">{{ t('restocking.budgetHint') }}</div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.summary.budget') }}</div>
          <div class="stat-value">{{ formatMoney(budget) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.summary.recommendedTotal') }}</div>
          <div class="stat-value">{{ formatPrice(recommendedTotal) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.summary.remaining') }}</div>
          <div class="stat-value">{{ formatPrice(remaining) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.summary.longestLeadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { days: longestLeadTime }) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header action-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ recommendations.length }})</h3>
          <button
            type="button"
            class="place-order-btn"
            :disabled="recommendations.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="orderError" class="message message-error" role="alert">{{ orderError }}</div>
        <div v-if="submittedOrder" class="message message-success" role="status">
          {{ t('restocking.orderSuccess', { orderNumber: submittedOrder.order_number, days: submittedOrder.lead_time_days }) }}
          <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
        </div>

        <div v-if="recommendations.length === 0" class="empty-state">{{ t('restocking.emptyState') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="rec in recommendations" :key="rec.item_sku">
                <td><strong>{{ rec.item_sku }}</strong></td>
                <td>{{ translateProductName(rec.item_name) }}</td>
                <td>
                  <span :class="['badge', rec.trend]">{{ t(`trends.${rec.trend}`) }}</span>
                </td>
                <td class="num">{{ rec.quantity }}</td>
                <td class="num">{{ formatPrice(rec.unit_cost) }}</td>
                <td class="num"><strong>{{ formatPrice(rec.line_total) }}</strong></td>
                <td class="num">{{ t('restocking.days', { days: rec.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const budget = ref(25000)
    const submitting = ref(false)
    const submittedOrder = ref(null)
    const orderError = ref(null)

    const formatMoney = (amount) => formatCurrency(amount, currentCurrency.value)
    // Prices and spend totals keep cents so that quantity x unit cost visibly adds up
    const formatPrice = (amount) => formatCurrencyWithDecimals(amount, currentCurrency.value, 2)

    const recommendations = computed(() => {
      const candidates = forecasts.value
        .filter(f =>
          f.forecasted_demand > f.current_demand &&
          Number(f.unit_cost) > 0 &&
          f.lead_time_days != null
        )
        .map(f => ({ ...f, gap: f.forecasted_demand - f.current_demand }))
        .sort((a, b) => b.gap - a.gap)

      let remainingBudget = budget.value
      const result = []
      for (const c of candidates) {
        let quantity = c.gap
        if (c.gap * c.unit_cost > remainingBudget) {
          quantity = Math.floor(remainingBudget / c.unit_cost)
        }
        if (quantity <= 0) continue
        const lineTotal = quantity * c.unit_cost
        remainingBudget -= lineTotal
        result.push({
          item_sku: c.item_sku,
          item_name: c.item_name,
          trend: c.trend,
          quantity,
          unit_cost: c.unit_cost,
          line_total: lineTotal,
          lead_time_days: c.lead_time_days
        })
      }
      return result
    })

    const recommendedTotal = computed(() =>
      recommendations.value.reduce((sum, r) => sum + r.line_total, 0)
    )
    const remaining = computed(() => budget.value - recommendedTotal.value)
    const longestLeadTime = computed(() =>
      recommendations.value.reduce((max, r) => Math.max(max, r.lead_time_days), 0)
    )

    const loadForecasts = async () => {
      try {
        loading.value = true
        error.value = null
        forecasts.value = await api.getDemandForecasts()
      } catch (err) {
        error.value = t('restocking.loadError') + ': ' + err.message
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (submitting.value || recommendations.value.length === 0) return
      submitting.value = true
      submittedOrder.value = null
      orderError.value = null
      try {
        submittedOrder.value = await api.createRestockingOrder(
          recommendations.value.map(r => ({ item_sku: r.item_sku, quantity: r.quantity }))
        )
      } catch (err) {
        const detail = err.response && err.response.data && err.response.data.detail
        orderError.value = typeof detail === 'string'
          ? detail
          : (Array.isArray(detail) ? detail.map(d => d.msg).join('; ') : t('restocking.orderError'))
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
      recommendedTotal,
      remaining,
      longestLeadTime,
      submitting,
      submittedOrder,
      orderError,
      formatMoney,
      formatPrice,
      placeOrder,
      translateProductName
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 1rem;
}

.budget-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-value {
  font-size: 2rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #3b82f6;
  cursor: pointer;
}

.budget-hint {
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.action-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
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
  transition: background 0.2s;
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

.message {
  margin: 0 1.5rem 1rem;
  padding: 0.75rem 1rem;
  border-radius: 6px;
  font-size: 0.875rem;
}

.message-success {
  background: #d1fae5;
  color: #065f46;
  border: 1px solid #10b981;
}

.message-success a {
  margin-left: 0.5rem;
  color: #065f46;
  font-weight: 600;
  text-decoration: underline;
}

.message-error {
  background: #fee2e2;
  color: #991b1b;
  border: 1px solid #ef4444;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.num {
  text-align: right;
}
</style>
