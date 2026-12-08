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
          <label for="budget-slider" class="budget-label">{{ t('restocking.budget') }}</label>
          <div class="budget-amount">{{ money(budget) }}</div>
        </div>
        <input
          id="budget-slider"
          v-model.number="budget"
          class="budget-slider"
          type="range"
          min="0"
          :max="sliderMax"
          step="100"
        />
        <div class="budget-hint">{{ t('restocking.budgetHint') }}</div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ money(budget) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.estimatedSpend') }}</div>
          <div class="stat-value">{{ money(estimatedSpend) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ money(remaining) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.estLeadTime') }}</div>
          <div class="stat-value">{{ t('restocking.leadTimeDays', { days: estLeadTime }) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendedItems') }} ({{ recommended.length }})</h3>
          <button class="place-order-btn" :disabled="!recommended.length || submitting" @click="placeOrder">
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="orderResult" class="order-message order-success">
          {{ t('restocking.orderSuccess', { orderNumber: orderResult.order_number, date: formatDate(orderResult.expected_delivery) }) }}
          <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
        </div>
        <div v-if="orderError" class="order-message order-error">{{ orderError }}</div>

        <div v-if="!recommended.length" class="empty-state">{{ t('restocking.noItems') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.itemName') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
                <th>{{ t('restocking.table.supplier') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in recommended" :key="item.item_sku">
                <td><strong>{{ item.item_sku }}</strong></td>
                <td>{{ item.item_name }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td>{{ item.forecasted_demand }}</td>
                <td>{{ money(item.unit_cost) }}</td>
                <td><strong>{{ money(item.forecasted_demand * item.unit_cost) }}</strong></td>
                <td>{{ t('restocking.leadTimeDays', { days: item.lead_time_days }) }}</td>
                <td>{{ item.supplier }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency } from '../utils/currency'

// Work in integer cents so float rounding never drops an item at max budget
const toCents = (usd) => Math.round(usd * 100)

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const budget = ref(0)
    const submitting = ref(false)
    const orderResult = ref(null)
    const orderError = ref(null)

    const money = (usd) => formatCurrency(usd, currentCurrency.value)

    // Total cost of restocking every item at its forecasted demand
    const maxBudget = computed(() =>
      forecasts.value.reduce((sum, f) => sum + toCents(f.forecasted_demand * f.unit_cost), 0) / 100
    )

    // Round up to the slider step so the slider's top end always covers every item
    const sliderMax = computed(() => Math.ceil(maxBudget.value / 100) * 100)

    const growth = (f) => (f.current_demand > 0 ? (f.forecasted_demand - f.current_demand) / f.current_demand : 0)

    const recommended = computed(() => {
      let remainingCents = toCents(budget.value)
      // Sort a copy; never mutate the source ref
      const sorted = [...forecasts.value].sort((a, b) => growth(b) - growth(a))
      const picked = []
      for (const f of sorted) {
        // Server rejects quantity <= 0 (422), so never recommend zero/negative forecasts
        if (!(f.forecasted_demand > 0)) continue
        const lineCents = toCents(f.forecasted_demand * f.unit_cost)
        // Greedy skip-and-continue: an item that does not fit is skipped, cheaper later ones may still fit
        if (lineCents <= remainingCents) {
          picked.push(f)
          remainingCents -= lineCents
        }
      }
      return picked
    })

    const estimatedSpend = computed(() =>
      recommended.value.reduce((sum, f) => sum + toCents(f.forecasted_demand * f.unit_cost), 0) / 100
    )
    const remaining = computed(() => Math.max(0, toCents(budget.value) - toCents(estimatedSpend.value)) / 100)
    const estLeadTime = computed(() =>
      recommended.value.reduce((max, f) => Math.max(max, f.lead_time_days || 0), 0)
    )

    // API dates are plain YYYY-MM-DD; parse as local date parts to avoid timezone shifts
    const formatDate = (value) => {
      const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(value || '')
      const d = m ? new Date(+m[1], +m[2] - 1, +m[3]) : new Date(value)
      if (isNaN(d.getTime())) return value || ''
      return d.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric', month: 'short', day: 'numeric'
      })
    }

    const loadForecasts = async () => {
      try {
        loading.value = true
        error.value = null
        forecasts.value = await api.getDemandForecasts()
        budget.value = sliderMax.value
      } catch (err) {
        console.error('Load error:', err)
        error.value = t('restocking.loadError')
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (submitting.value || !recommended.value.length) return
      submitting.value = true
      orderResult.value = null
      orderError.value = null
      try {
        orderResult.value = await api.createRestockOrder({
          budget: budget.value,
          items: recommended.value.map(f => ({ sku: f.item_sku, quantity: f.forecasted_demand }))
        })
      } catch (err) {
        console.error('Order error:', err)
        // FastAPI 422 detail is an array; only surface it when it is a plain string
        const detail = err.response?.data?.detail
        orderError.value = typeof detail === 'string' ? detail : t('restocking.orderError')
      } finally {
        submitting.value = false
      }
    }

    // A changed budget means a different order: drop the stale banner so the old
    // success message is not mistaken for the new selection or re-submitted blindly
    watch(budget, () => {
      orderResult.value = null
      orderError.value = null
    })

    onMounted(loadForecasts)

    return {
      t, loading, error, budget, sliderMax, recommended, estimatedSpend, remaining,
      estLeadTime, submitting, orderResult, orderError, money, formatDate, placeOrder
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

.budget-amount {
  font-size: 2.25rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  height: 6px;
  appearance: none;
  background: #e2e8f0;
  border-radius: 3px;
  outline: none;
  cursor: pointer;
}

.budget-slider::-webkit-slider-thumb {
  appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #0f172a;
  border: 2px solid white;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
}

.budget-slider::-moz-range-thumb {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #0f172a;
  border: 2px solid white;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.3);
}

.budget-hint {
  margin-top: 0.75rem;
  font-size: 0.813rem;
  color: #64748b;
}

.place-order-btn {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-weight: 600;
  cursor: pointer;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.order-message {
  margin: 0 1.5rem 1rem;
  padding: 0.75rem 1rem;
  border-radius: 6px;
  font-size: 0.875rem;
}

.order-success {
  background: #d1fae5;
  color: #065f46;
}

.order-success a {
  margin-left: 0.5rem;
  font-weight: 600;
  color: #065f46;
}

.order-error {
  background: #fee2e2;
  color: #991b1b;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}
</style>
