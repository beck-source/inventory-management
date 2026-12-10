<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card budget-card">
      <div class="budget-row">
        <label for="budget-slider" class="budget-label">{{ t('restocking.budgetLabel') }}</label>
        <span class="budget-value">{{ money(budget) }}</span>
      </div>
      <input
        id="budget-slider"
        v-model.number="budget"
        type="range"
        class="budget-slider"
        :min="BUDGET_MIN"
        :max="BUDGET_MAX"
        :step="BUDGET_STEP"
        :aria-label="t('restocking.budgetSlider')"
      />
      <div class="budget-scale">
        <span>{{ money(BUDGET_MIN) }}</span>
        <span>{{ money(BUDGET_MAX) }}</span>
      </div>
    </div>

    <div v-if="loading && !recommendation" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error && !recommendation" class="error">{{ error }}</div>
    <div v-else-if="recommendation">
      <div v-if="error" class="error">{{ error }}</div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ money(recommendation.budget) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ money(recommendation.total_cost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ money(recommendation.remaining_budget) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.itemsCount') }}</div>
          <div class="stat-value">{{ recommendation.items.length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header header-with-action">
          <h3 class="card-title">
            {{ t('restocking.recommendedItems') }} ({{ recommendation.items.length }})
            <span v-if="loading" class="updating">{{ t('restocking.updating') }}</span>
          </h3>
          <button class="place-order-btn" :disabled="!canPlaceOrder" @click="placeOrder">
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="orderError" class="error" role="alert">{{ orderError }}</div>
        <div v-if="confirmation" class="confirmation" role="status">
          <span>
            {{ t('restocking.orderPlaced', {
              orderNumber: confirmation.order_number,
              days: confirmation.lead_time_days
            }) }}
          </span>
          <router-link to="/orders" class="confirmation-link">{{ t('restocking.viewOrders') }}</router-link>
        </div>

        <div v-if="recommendation.items.length === 0" class="empty-state">
          {{ t('restocking.empty') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.demandGap') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in recommendation.items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ item.name }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ trendLabel(item.trend) }}</span>
                </td>
                <td>{{ item.demand_gap }}</td>
                <td>
                  <strong>{{ item.quantity }}</strong>
                  <span v-if="!item.fully_funded" class="badge warning partial-badge">
                    {{ t('restocking.partial') }}
                  </span>
                </td>
                <td>{{ money(item.unit_cost) }}</td>
                <td><strong>{{ money(item.total_cost) }}</strong></td>
                <td>{{ t('restocking.leadTimeDays', { count: item.lead_time_days }) }}</td>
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
import { formatCurrency } from '../utils/currency'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency } = useI18n()

    // Slider bounds (USD). Full funding of the forecast is roughly 40,000.
    const BUDGET_MIN = 0
    const BUDGET_MAX = 50000
    const BUDGET_STEP = 500
    const DEBOUNCE_MS = 250

    const budget = ref(10000)
    const recommendation = ref(null)
    const loading = ref(true)
    const error = ref(null)
    const submitting = ref(false)
    const orderError = ref(null)
    const confirmation = ref(null)

    const money = (amount) => formatCurrency(amount, currentCurrency.value)

    // The trends.* keys are lowercase; fall back to raw value for unknown trends
    const trendLabel = (trend) => {
      const key = `trends.${trend}`
      const label = t(key)
      return label === key ? trend : label
    }

    // Monotonic counter: only the response of the most recent request may update state.
    // Without it, a slow response for an earlier slider value could overwrite a newer one.
    let requestId = 0

    const loadRecommendations = async () => {
      const myId = ++requestId
      loading.value = true
      try {
        const data = await api.getRestockingRecommendations(budget.value)
        if (myId !== requestId) return // stale response, ignore
        recommendation.value = data
        error.value = null
      } catch (err) {
        if (myId !== requestId) return
        error.value = t('restocking.loadError') + ': ' + err.message
      } finally {
        // Only the latest request controls the loading flag
        if (myId === requestId) loading.value = false
      }
    }

    // Debounce slider changes so dragging does not fire a request per step
    let debounceTimer = null
    watch(budget, () => {
      // Budget changed: any previous confirmation/error no longer describes what is shown
      confirmation.value = null
      orderError.value = null
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, DEBOUNCE_MS)
    })

    // Disable while the shown recommendation is out of date (a refresh is pending/in flight),
    // so the order never uses a budget that differs from the visible items.
    const canPlaceOrder = computed(() => {
      return !!recommendation.value &&
        recommendation.value.items.length > 0 &&
        !submitting.value &&
        !loading.value
    })

    const placeOrder = async () => {
      if (!canPlaceOrder.value) return
      submitting.value = true
      orderError.value = null
      confirmation.value = null
      try {
        // Use the budget the recommendation was computed with, not the live slider value
        const result = await api.placeRestockingOrder({
          items: recommendation.value.items.map(i => ({ sku: i.sku, quantity: i.quantity })),
          budget: recommendation.value.budget
        })
        confirmation.value = result
        await loadRecommendations()
      } catch (err) {
        // Backend returns { detail } on 400 errors
        orderError.value = err.response?.data?.detail || t('restocking.orderError')
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadRecommendations)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      BUDGET_MIN,
      BUDGET_MAX,
      BUDGET_STEP,
      budget,
      recommendation,
      loading,
      error,
      submitting,
      orderError,
      confirmation,
      canPlaceOrder,
      money,
      trendLabel,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: var(--space-6);
  margin-bottom: var(--space-6);
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: var(--space-3);
}

.budget-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--color-text-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-value {
  font-size: 1.75rem;
  font-weight: 700;
  color: var(--color-text);
}

.budget-slider {
  width: 100%;
  accent-color: #3b82f6;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: var(--color-text-muted);
  margin-top: var(--space-1);
}

.header-with-action {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-4);
}

.updating {
  margin-left: var(--space-3);
  font-size: 0.813rem;
  font-weight: 400;
  color: var(--color-text-muted);
}

.place-order-btn {
  background: var(--color-text);
  color: white;
  border: none;
  border-radius: var(--radius-sm);
  padding: var(--space-2) var(--space-5);
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: var(--color-border-strong);
  cursor: not-allowed;
}

.confirmation {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-4);
  margin: 0 0 var(--space-4);
  padding: var(--space-3) var(--space-4);
  background: #d1fae5;
  border: 1px solid #10b981;
  border-radius: var(--radius-sm);
  color: #065f46;
  font-size: 0.875rem;
}

.confirmation-link {
  color: #065f46;
  font-weight: 600;
  text-decoration: underline;
  white-space: nowrap;
}

.empty-state {
  padding: var(--space-8);
  text-align: center;
  color: var(--color-text-muted);
}

.partial-badge {
  margin-left: var(--space-2);
}
</style>
