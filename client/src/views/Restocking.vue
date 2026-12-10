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
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-label {
  display: block;
  font-size: 0.875rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-readout {
  font-size: 2.5rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0.5rem 0 1rem;
}

.budget-slider {
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: 8px;
  border-radius: 4px;
  background: #e2e8f0;
  outline: none;
  cursor: pointer;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #3b82f6;
  border: 3px solid white;
  box-shadow: 0 1px 4px rgba(15, 23, 42, 0.3);
  cursor: pointer;
}

.budget-slider::-moz-range-track {
  height: 8px;
  border-radius: 4px;
  background: #e2e8f0;
}

.budget-slider::-moz-range-thumb {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #3b82f6;
  border: 3px solid white;
  box-shadow: 0 1px 4px rgba(15, 23, 42, 0.3);
  cursor: pointer;
}

.budget-slider:focus-visible::-webkit-slider-thumb {
  box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.35);
}

.budget-slider:focus-visible::-moz-range-thumb {
  box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.35);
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
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}

.refreshing {
  opacity: 0.7;
  transition: opacity 0.2s;
}

.place-order-btn {
  background: #3b82f6;
  color: white;
  border: none;
  border-radius: 8px;
  padding: 0.5rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.place-order-btn:hover:not(:disabled) {
  background: #2563eb;
}

.place-order-btn:disabled {
  background: #94a3b8;
  cursor: not-allowed;
}

.confirmation {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  background: #d1fae5;
  border: 1px solid #10b981;
  color: #065f46;
  border-radius: 8px;
  padding: 0.75rem 1rem;
  margin-bottom: 1.5rem;
  font-weight: 500;
}

.confirmation-link {
  color: #047857;
  font-weight: 600;
  text-decoration: underline;
  white-space: nowrap;
}

.empty {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.partial-badge {
  margin-left: 0.5rem;
}
</style>
