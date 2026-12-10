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
          <h3 class="card-title">{{ t('restocking.budget') }}</h3>
        </div>
        <div class="budget-body">
          <div class="budget-value">{{ formatCurrency(budgetUsd, currentCurrency) }}</div>
          <input
            v-model.number="sliderValue"
            type="range"
            class="budget-slider"
            :min="0"
            :max="sliderMax"
            :step="sliderStep"
            :aria-label="t('restocking.budget')"
          />
          <div class="slider-labels">
            <span>{{ formatCurrency(0, currentCurrency) }}</span>
            <span>{{ formatCurrency(maxUsd, currentCurrency) }}</span>
          </div>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatCurrencyWithDecimals(budgetCents / 100, currentCurrency, 2) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.orderTotal') }}</div>
          <div class="stat-value">{{ formatCurrencyWithDecimals(recommendation.totalCents / 100, currentCurrency, 2) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatCurrencyWithDecimals(recommendation.remainingCents / 100, currentCurrency, 2) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.leadTime') }}</div>
          <div class="stat-value">{{ leadTimeLabel }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }}</h3>
        </div>

        <div v-if="!lines.length" class="empty-message">{{ emptyMessage }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.itemName') }}</th>
                <th>{{ t('restocking.table.growth') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="line in lines" :key="line.sku">
                <td><strong>{{ line.sku }}</strong></td>
                <td>{{ translateProductName(line.name) || line.name }}</td>
                <td>{{ (line.growth * 100).toFixed(1) }}%</td>
                <td>
                  {{ line.quantity }} / {{ line.needed }}
                  <span v-if="line.partial" class="badge warning partial-badge">{{ t('restocking.partial') }}</span>
                </td>
                <td>{{ formatCurrencyWithDecimals(line.unitCost, currentCurrency, 2) }}</td>
                <td><strong>{{ formatCurrencyWithDecimals(line.lineTotal, currentCurrency, 2) }}</strong></td>
                <td>{{ t('restocking.days', { count: line.leadTime }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="order-actions">
          <button
            type="button"
            class="place-order-btn"
            :disabled="!lines.length || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="successMessage" class="banner banner-success">
          <span>{{ successMessage }}</span>
          <router-link to="/orders">{{ t('restocking.viewInOrders') }}</router-link>
        </div>
        <div v-if="submitError" class="banner banner-error">{{ submitError }}</div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import {
  formatCurrency,
  formatCurrencyWithDecimals,
  convertAmount,
  convertToUsd
} from '../utils/currency'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])

    // Canonical budget in USD; survives language/currency switches
    const budgetUsd = ref(0)

    const submitting = ref(false)
    const successMessage = ref('')
    const submitError = ref('')

    // Candidates: demand is growing and an increase is actually needed.
    // Items with a non-positive unit cost are skipped to avoid dividing by zero.
    const candidates = computed(() => {
      return forecasts.value
        .filter(f =>
          f.trend !== 'decreasing' &&
          f.current_demand > 0 &&
          f.forecasted_demand > f.current_demand &&
          Math.round(f.unit_cost * 100) > 0
        )
        .map(f => ({
          sku: f.item_sku,
          name: f.item_name,
          growth: (f.forecasted_demand - f.current_demand) / f.current_demand,
          needed: f.forecasted_demand - f.current_demand,
          unitCents: Math.round(f.unit_cost * 100),
          unitCost: f.unit_cost,
          leadTime: f.lead_time_days
        }))
        .sort((a, b) => (b.growth - a.growth) || a.sku.localeCompare(b.sku))
    })

    // Slider max: full cost of every candidate line, rounded up to the next $50
    const maxUsd = computed(() => {
      const totalCents = candidates.value.reduce((sum, c) => sum + c.needed * c.unitCents, 0)
      return Math.ceil(totalCents / 100 / 50) * 50
    })

    // Slider works in the display currency; reads/writes go through the USD ref
    const sliderValue = computed({
      get: () => convertAmount(budgetUsd.value, currentCurrency.value),
      set: (v) => {
        const n = Number(v)
        if (Number.isFinite(n)) budgetUsd.value = convertToUsd(n, currentCurrency.value)
      }
    })
    const sliderMax = computed(() => convertAmount(maxUsd.value, currentCurrency.value))
    const sliderStep = computed(() => (currentCurrency.value === 'JPY' ? 5000 : 50))

    // Integer cents avoid floating point drift; 1e-6 absorbs representation error (e.g. 19.99*100)
    const budgetCents = computed(() => Math.floor(budgetUsd.value * 100 + 1e-6))

    // Greedy allocation: highest growth first, buying as much as the remaining budget allows.
    // Keep walking after a partial line since cheaper lower-ranked items may still fit.
    const recommendation = computed(() => {
      let remaining = budgetCents.value
      const result = []
      for (const c of candidates.value) {
        const qty = Math.min(c.needed, Math.floor(remaining / c.unitCents))
        if (qty > 0) {
          result.push({
            sku: c.sku,
            name: c.name,
            quantity: qty,
            needed: c.needed,
            unitCost: c.unitCost,
            lineTotal: (qty * c.unitCents) / 100,
            growth: c.growth,
            leadTime: c.leadTime,
            partial: qty < c.needed
          })
          remaining -= qty * c.unitCents
        }
      }
      return { lines: result, remainingCents: remaining, totalCents: budgetCents.value - remaining }
    })

    const lines = computed(() => recommendation.value.lines)

    const leadTimeLabel = computed(() => {
      if (!lines.value.length) return '-'
      const days = Math.max(...lines.value.map(l => l.leadTime))
      return t('restocking.days', { count: days })
    })

    const emptyMessage = computed(() => {
      if (!candidates.value.length) return t('restocking.emptyNone')
      if (budgetCents.value <= 0) return t('restocking.emptyZero')
      const cheapest = Math.min(...candidates.value.map(c => c.unitCost))
      return t('restocking.emptyTooSmall', {
        amount: formatCurrencyWithDecimals(cheapest, currentCurrency.value, 2)
      })
    })

    // Any budget change invalidates the previous result banner
    watch(budgetUsd, () => {
      successMessage.value = ''
      submitError.value = ''
    })

    const formatDate = (value) => {
      const d = new Date(value)
      if (isNaN(d.getTime())) return '-'
      return d.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    const errorText = (err) => {
      const detail = err.response?.data?.detail
      if (Array.isArray(detail)) {
        // FastAPI validation errors: [{ msg, loc, ... }]
        return detail.map(d => (d && d.msg) || JSON.stringify(d)).join('; ')
      }
      if (detail && typeof detail === 'object') return JSON.stringify(detail)
      return detail || err.message
    }

    const placeOrder = async () => {
      if (!lines.value.length || submitting.value) return
      submitting.value = true
      successMessage.value = ''
      submitError.value = ''
      try {
        const order = await api.createRestockingOrder({
          budget: Number(budgetUsd.value.toFixed(2)),
          items: lines.value.map(l => ({ sku: l.sku, quantity: l.quantity }))
        })
        successMessage.value = t('restocking.success', {
          orderNumber: order.order_number,
          date: formatDate(order.expected_delivery),
          days: order.lead_time_days
        })
      } catch (err) {
        submitError.value = t('restocking.error', { message: errorText(err) })
      } finally {
        submitting.value = false
      }
    }

    const loadData = async () => {
      try {
        loading.value = true
        error.value = null
        forecasts.value = await api.getDemandForecasts()
        budgetUsd.value = Math.min(5000, maxUsd.value)
      } catch (err) {
        error.value = 'Failed to load demand forecasts: ' + err.message
      } finally {
        loading.value = false
      }
    }

    onMounted(loadData)

    return {
      t,
      loading,
      error,
      currentCurrency,
      translateProductName,
      formatCurrency,
      formatCurrencyWithDecimals,
      budgetUsd,
      budgetCents,
      maxUsd,
      sliderValue,
      sliderMax,
      sliderStep,
      recommendation,
      lines,
      leadTimeLabel,
      emptyMessage,
      submitting,
      successMessage,
      submitError,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card {
  margin-bottom: 1.5rem;
}

.budget-body {
  padding: 0 1.5rem 1.5rem;
}

.budget-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 1rem;
}

.budget-slider {
  width: 100%;
  accent-color: #2563eb;
  height: 6px;
  cursor: pointer;
}

.slider-labels {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.empty-message {
  padding: 1.5rem;
  color: #64748b;
  text-align: center;
}

.partial-badge {
  margin-left: 0.5rem;
}

.order-actions {
  display: flex;
  justify-content: flex-end;
  padding: 1rem 1.5rem;
  border-top: 1px solid #e2e8f0;
}

.place-order-btn {
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.625rem 1.25rem;
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  color: #64748b;
  cursor: not-allowed;
}

.banner {
  margin: 0 1.5rem 1.5rem;
  padding: 0.75rem 1rem;
  border-radius: 6px;
  font-size: 0.875rem;
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}

.banner-success {
  background: #dcfce7;
  color: #166534;
  border: 1px solid #bbf7d0;
}

.banner-success a {
  color: #166534;
  font-weight: 600;
  text-decoration: underline;
}

.banner-error {
  background: #fee2e2;
  color: #991b1b;
  border: 1px solid #fecaca;
}
</style>
