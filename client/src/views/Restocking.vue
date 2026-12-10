<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.subtitle') }}</p>
    </div>

    <div class="card budget-card">
      <label class="budget-label" for="restock-budget">{{ t('restocking.budget') }}</label>
      <div class="budget-readout">{{ currencySymbol }}{{ budget.toLocaleString() }}</div>
      <input
        id="restock-budget"
        v-model.number="budget"
        class="budget-slider"
        type="range"
        min="0"
        max="100000"
        step="1000"
        :aria-label="t('restocking.budget')"
        :aria-valuetext="`${currencySymbol}${budget.toLocaleString()}`"
      />
      <div class="budget-scale">
        <span>{{ currencySymbol }}0</span>
        <span>{{ currencySymbol }}100,000</span>
      </div>
    </div>

    <div v-if="loading && !result" class="loading">{{ t('common.loading') }}</div>
    <div v-else>
      <div v-if="error" class="error">{{ error }}</div>

      <div v-if="result">
        <div class="stats-grid">
          <div class="stat-card info">
            <div class="stat-label">{{ t('restocking.budget') }}</div>
            <div class="stat-value">{{ currencySymbol }}{{ result.budget.toLocaleString() }}</div>
          </div>
          <div class="stat-card warning">
            <div class="stat-label">{{ t('restocking.spend') }}</div>
            <div class="stat-value">{{ currencySymbol }}{{ result.total_cost.toLocaleString() }}</div>
          </div>
          <div class="stat-card success">
            <div class="stat-label">{{ t('restocking.remaining') }}</div>
            <div class="stat-value">{{ currencySymbol }}{{ result.remaining_budget.toLocaleString() }}</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">{{ t('restocking.leadTime') }}</div>
            <div class="stat-value">{{ t('restocking.days', { count: result.lead_time_days }) }}</div>
          </div>
        </div>

        <div v-if="orderResult" class="confirmation" role="status">
          <span>{{ t('restocking.orderPlaced', { number: orderResult.order_number, count: orderResult.lead_time_days }) }}</span>
          <router-link to="/orders" class="confirmation-link">{{ t('restocking.viewOrders') }}</router-link>
        </div>
        <div v-if="orderError" class="error" role="alert">{{ orderError }}</div>

        <div class="card" :class="{ refreshing: loading }">
          <div class="card-header header-row">
            <h3 class="card-title">{{ t('restocking.recommended') }} ({{ recommended.length }})</h3>
            <button
              type="button"
              class="place-order-btn"
              :disabled="recommended.length === 0 || submitting"
              @click="placeOrder"
            >
              {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
            </button>
          </div>
          <div v-if="recommended.length === 0" class="empty">{{ t('restocking.none') }}</div>
          <div v-else class="table-container">
            <table>
              <thead>
                <tr>
                  <th>{{ t('restocking.table.sku') }}</th>
                  <th>{{ t('restocking.table.product') }}</th>
                  <th>{{ t('restocking.table.trend') }}</th>
                  <th>{{ t('restocking.table.shortfall') }}</th>
                  <th>{{ t('restocking.table.quantity') }}</th>
                  <th>{{ t('restocking.table.unitCost') }}</th>
                  <th>{{ t('restocking.table.lineCost') }}</th>
                  <th>{{ t('restocking.table.leadTime') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in recommended" :key="item.sku">
                  <td><strong>{{ item.sku }}</strong></td>
                  <td>{{ translateProductName(item.name) }}</td>
                  <td>
                    <span :class="['badge', item.trend]" :title="`${t('restocking.growth')}: ${item.growth_pct}%`">
                      {{ t(`trends.${item.trend}`) }}
                    </span>
                  </td>
                  <td>{{ item.need.toLocaleString() }}</td>
                  <td>
                    <strong>{{ item.quantity.toLocaleString() }}</strong>
                    <span v-if="item.partial" class="badge warning partial-badge">{{ t('restocking.partial') }}</span>
                  </td>
                  <td>{{ currencySymbol }}{{ item.unit_cost.toLocaleString() }}</td>
                  <td><strong>{{ currencySymbol }}{{ item.line_cost.toLocaleString() }}</strong></td>
                  <td>{{ t('restocking.days', { count: item.lead_time_days }) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div v-if="skipped.length > 0" class="card">
          <div class="card-header">
            <h3 class="card-title">{{ t('restocking.skipped') }} ({{ skipped.length }})</h3>
          </div>
          <div class="table-container">
            <table>
              <thead>
                <tr>
                  <th>{{ t('restocking.table.sku') }}</th>
                  <th>{{ t('restocking.table.product') }}</th>
                  <th>{{ t('restocking.table.trend') }}</th>
                  <th>{{ t('restocking.table.reason') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in skipped" :key="item.sku">
                  <td><strong>{{ item.sku }}</strong></td>
                  <td>{{ translateProductName(item.name) }}</td>
                  <td>
                    <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                  </td>
                  <td>{{ t(`restocking.reason.${item.reason}`) }}</td>
                </tr>
              </tbody>
            </table>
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

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const currencySymbol = computed(() => {
      return currentCurrency.value === 'JPY' ? '¥' : '$'
    })

    const budget = ref(50000)
    const loading = ref(true)
    const error = ref(null)
    const result = ref(null)
    const submitting = ref(false)
    const orderResult = ref(null)
    const orderError = ref(null)

    const recommended = computed(() => (result.value ? result.value.recommended : []))
    const skipped = computed(() => (result.value ? result.value.skipped : []))

    // Each request gets an id; only the latest one may write state,
    // so a slow earlier response can't overwrite a newer budget's result.
    let requestCounter = 0
    let debounceTimer = null

    const loadRecommendations = async () => {
      const requestId = ++requestCounter
      loading.value = true
      error.value = null
      try {
        const data = await api.getRestockRecommendations(budget.value)
        if (requestId !== requestCounter) return
        result.value = data
      } catch (err) {
        if (requestId !== requestCounter) return
        error.value = t('restocking.loadError')
        console.error('Restock load error:', err)
      } finally {
        if (requestId === requestCounter) loading.value = false
      }
    }

    // Debounce slider drags so we don't fire a request per step.
    // The previous result stays visible while refetching (no flicker).
    watch(budget, () => {
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, 300)
    })

    const placeOrder = async () => {
      if (submitting.value || recommended.value.length === 0) return
      submitting.value = true
      orderError.value = null
      orderResult.value = null
      try {
        // Send only sku and quantity: the server reprices from its own data,
        // so client-side prices/costs are never trusted.
        const created = await api.createRestockOrder({
          budget: budget.value,
          items: recommended.value.map(item => ({ sku: item.sku, quantity: item.quantity }))
        })
        orderResult.value = created
        await loadRecommendations()
      } catch (err) {
        const detail = err && err.response && err.response.data && err.response.data.detail
        const detailText = typeof detail === 'string' ? detail : ''
        orderError.value = detailText
          ? `${t('restocking.orderError')}: ${detailText}`
          : t('restocking.orderError')
        console.error('Restock order error:', err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadRecommendations)

    onBeforeUnmount(() => {
      clearTimeout(debounceTimer)
      requestCounter++ // invalidate any in-flight request
    })

    return {
      t,
      currencySymbol,
      translateProductName,
      budget,
      loading,
      error,
      result,
      recommended,
      skipped,
      submitting,
      orderResult,
      orderError,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: var(--space-5);
  margin-bottom: var(--space-5);
}

.budget-label {
  display: block;
  font-size: var(--text-xs);
  font-weight: 600;
  color: var(--color-text-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-readout {
  font-size: 2.5rem;
  font-weight: 700;
  color: var(--color-text);
  margin: var(--space-2) 0 var(--space-4);
  font-variant-numeric: tabular-nums;
  line-height: var(--leading-tight);
}

.budget-slider {
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: 8px;
  border-radius: var(--radius-full);
  background: var(--color-border);
  outline: none;
  cursor: pointer;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 24px;
  height: 24px;
  border-radius: var(--radius-full);
  background: var(--color-primary);
  border: 3px solid var(--color-surface);
  box-shadow: var(--shadow-md);
  cursor: pointer;
}

.budget-slider::-moz-range-track {
  height: 8px;
  border-radius: var(--radius-full);
  background: var(--color-border);
}

.budget-slider::-moz-range-thumb {
  width: 18px;
  height: 18px;
  border-radius: var(--radius-full);
  background: var(--color-primary);
  border: 3px solid var(--color-surface);
  box-shadow: var(--shadow-md);
  cursor: pointer;
}

/* Focus ring in primary tint (rgba literal: custom props cannot be alpha-adjusted here) */
.budget-slider:focus-visible::-webkit-slider-thumb {
  box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.35);
}

.budget-slider:focus-visible::-moz-range-thumb {
  box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.35);
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  margin-top: var(--space-2);
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  font-variant-numeric: tabular-nums;
}

.header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-4);
}

.refreshing {
  opacity: 0.7;
  transition: opacity 0.2s ease;
}

.place-order-btn {
  height: 36px;
  background: var(--color-primary);
  color: #fff;
  border: none;
  border-radius: var(--radius-md);
  padding: 0 var(--space-4);
  font-size: var(--text-base);
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.15s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: var(--color-primary-hover);
}

.place-order-btn:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.place-order-btn:disabled {
  background: var(--color-text-subtle);
  cursor: not-allowed;
}

.confirmation {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-4);
  background: var(--color-success-tint);
  border: 1px solid var(--color-success);
  color: var(--color-text);
  border-radius: var(--radius-md);
  padding: var(--space-3) var(--space-4);
  margin-bottom: var(--space-5);
  font-weight: 500;
}

.confirmation-link {
  color: var(--color-success);
  font-weight: 600;
  text-decoration: underline;
  white-space: nowrap;
}

.empty {
  padding: var(--space-6);
  text-align: center;
  color: var(--color-text-muted);
}

.partial-badge {
  margin-left: var(--space-2);
}
</style>
