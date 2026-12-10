<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading && !initialized" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error && !initialized" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.availableBudget') }}</h3>
          <span class="budget-value">{{ formatCurrency(budget, currentCurrency) }}</span>
        </div>
        <input
          type="range"
          class="budget-slider"
          min="0"
          :max="maxBudget"
          step="100"
          v-model.number="budget"
          :aria-label="t('restocking.budget')"
        />
        <div class="slider-labels">
          <span>{{ formatCurrency(0, currentCurrency) }}</span>
          <span>{{ formatCurrency(maxBudget, currentCurrency) }}</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatCurrency(budget, currentCurrency) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.plannedSpend') }}</div>
          <div class="stat-value">{{ formatCurrency(plan.total_cost, currentCurrency) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatCurrency(plan.remaining_budget, currentCurrency) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.itemsToRestock') }}</div>
          <div class="stat-value">{{ items.length }}</div>
        </div>
      </div>

      <div v-if="placedOrder" class="success-banner">
        <span>
          {{ t('restocking.orderPlaced', {
            orderNumber: placedOrder.order_number,
            total: formatCurrency(placedOrder.total_value, currentCurrency),
            date: formatDate(placedOrder.expected_delivery)
          }) }}
        </span>
        <router-link to="/orders" class="banner-link">{{ t('restocking.viewInOrders') }}</router-link>
      </div>
      <div v-if="error" class="error">{{ error }}</div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
          <button
            type="button"
            class="place-order-btn"
            :disabled="loading || submitting || items.length === 0"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.warehouse') }}</th>
                <th>{{ t('restocking.table.onHand') }}</th>
                <th>{{ t('restocking.table.forecast') }}</th>
                <th>{{ t('restocking.table.shortfall') }}</th>
                <th>{{ t('restocking.table.recommendedQty') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="items.length === 0">
                <td colspan="10">{{ t('restocking.noRecommendations') }}</td>
              </tr>
              <tr v-for="item in items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>{{ translateWarehouse(item.warehouse) }}</td>
                <td>{{ item.quantity_on_hand }}</td>
                <td>{{ item.forecasted_demand }}</td>
                <td>{{ item.shortfall }}</td>
                <td>
                  <strong>{{ item.recommended_quantity }}</strong>
                  <!-- "Partial": the budget could not cover the full shortfall for this item -->
                  <span
                    v-if="item.recommended_quantity < item.shortfall"
                    class="badge warning partial-badge"
                  >
                    {{ t('restocking.partial') }}
                  </span>
                </td>
                <td>{{ formatCurrency(item.unit_cost, currentCurrency) }}</td>
                <td><strong>{{ formatCurrency(item.line_total, currentCurrency) }}</strong></td>
                <td>{{ t('restocking.days', { count: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency } from '../utils/currency'

const SLIDER_STEP = 100
const DEBOUNCE_MS = 250

export default {
  name: 'Restocking',
  setup() {
    const { t, currentLocale, currentCurrency, translateProductName, translateWarehouse } = useI18n()

    const loading = ref(true)
    const initialized = ref(false)
    const submitting = ref(false)
    const error = ref(null)
    const maxBudget = ref(0)
    // Budget is always in USD; only the displayed amounts are converted
    const budget = ref(0)
    const plan = ref({ total_cost: 0, remaining_budget: 0, items: [] })
    const placedOrder = ref(null)

    const items = computed(() => plan.value.items)

    // Request counter: only the latest request may update the plan, so slow
    // responses that arrive out of order are ignored
    let requestId = 0
    let debounceTimer = null

    const loadPlan = async () => {
      const myRequest = ++requestId
      try {
        loading.value = true
        const data = await api.getRestockRecommendations(budget.value)
        if (myRequest !== requestId) return
        plan.value = data
        error.value = null
      } catch (err) {
        if (myRequest !== requestId) return
        error.value = 'Failed to load recommendations: ' + err.message
      } finally {
        if (myRequest === requestId) loading.value = false
      }
    }

    // Debounce: the slider fires on every tick while dragging, so only fetch
    // once it has been still for DEBOUNCE_MS. The displayed value updates immediately.
    watch(budget, () => {
      if (!initialized.value) return
      // Mark loading right away so Place Order can't submit a plan for a stale budget,
      // and invalidate any in-flight request so its response can't clear loading early
      loading.value = true
      requestId++
      // The plan is about to change, so the last order's banner no longer describes it
      placedOrder.value = null
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadPlan, DEBOUNCE_MS)
    })

    const init = async () => {
      try {
        // No budget returns the full plan, which tells us max_budget
        const full = await api.getRestockRecommendations()
        maxBudget.value = full.max_budget
        budget.value = Math.round(full.max_budget * 0.5 / SLIDER_STEP) * SLIDER_STEP
        await loadPlan()
        initialized.value = true
      } catch (err) {
        error.value = 'Failed to load recommendations: ' + err.message
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (items.value.length === 0) return
      try {
        submitting.value = true
        error.value = null
        placedOrder.value = null
        placedOrder.value = await api.createRestockOrder({
          budget: budget.value,
          items: items.value.map(i => ({ sku: i.sku, quantity: i.recommended_quantity }))
        })
      } catch (err) {
        const detail = err.response?.data?.detail
        // 422 returns a list of validation errors; 400/404 return a string
        error.value = Array.isArray(detail)
          ? detail.map(d => d.msg).join('; ')
          : (detail || 'Failed to place order: ' + err.message)
      } finally {
        submitting.value = false
      }
    }

    const formatDate = (dateString) => {
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return dateString
      return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    onMounted(init)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      loading,
      initialized,
      submitting,
      error,
      maxBudget,
      budget,
      plan,
      items,
      placedOrder,
      currentCurrency,
      formatCurrency,
      formatDate,
      placeOrder,
      translateProductName,
      translateWarehouse
    }
  }
}
</script>

<style scoped>
.budget-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: 6px;
  border-radius: 3px;
  background: #e2e8f0;
  outline: none;
  cursor: pointer;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #0f172a;
  border: 3px solid white;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.4);
}

.budget-slider::-moz-range-thumb {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #0f172a;
  border: 3px solid white;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.4);
}

.budget-slider:focus-visible::-webkit-slider-thumb {
  outline: 2px solid #3b82f6;
  outline-offset: 2px;
}

.slider-labels {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.place-order-btn {
  padding: 0.5rem 1.25rem;
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #94a3b8;
  cursor: not-allowed;
}

.success-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1.5rem;
  padding: 1rem 1.25rem;
  background: #d1fae5;
  border: 1px solid #10b981;
  border-radius: 8px;
  color: #065f46;
  font-weight: 500;
}

.banner-link {
  color: #065f46;
  font-weight: 600;
  text-decoration: underline;
  white-space: nowrap;
}

.partial-badge {
  margin-left: 0.5rem;
}
</style>
