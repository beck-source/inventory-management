<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card">
      <div class="budget-control">
        <label for="restock-budget" class="budget-label">{{ t('restocking.budgetLabel') }}</label>
        <input
          id="restock-budget"
          v-model.number="budget"
          type="range"
          min="0"
          max="10000"
          step="100"
          class="budget-slider"
        />
        <div class="budget-value">{{ formatCurrency(budget, currentCurrency) }}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.recommendationsTitle') }}</h3>
      </div>

      <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="error" class="error">{{ error }}</div>
      <div v-else-if="items.length === 0" class="empty-message">{{ t('restocking.empty') }}</div>
      <div v-else>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>{{ item.quantity }}</td>
                <td>{{ formatCurrencyWithDecimals(item.unit_cost, currentCurrency, 2) }}</td>
                <td><strong>{{ formatCurrencyWithDecimals(item.line_total, currentCurrency, 2) }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="summary">
          <div class="summary-row">
            <span>{{ t('restocking.totalCost') }}</span>
            <strong>{{ formatCurrencyWithDecimals(totalCost, currentCurrency, 2) }}</strong>
          </div>
          <div class="summary-row">
            <span>{{ t('restocking.remainingBudget') }}</span>
            <strong>{{ formatCurrencyWithDecimals(remainingBudget, currentCurrency, 2) }}</strong>
          </div>
        </div>
      </div>
    </div>

    <div class="actions">
      <button
        type="button"
        class="btn btn-primary place-order-btn"
        :disabled="items.length === 0 || submitting"
        @click="placeOrder"
      >
        {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
      </button>
    </div>

    <div v-if="submitError" class="error" role="alert">{{ submitError }}</div>
    <div v-if="confirmation" class="confirmation" role="status">
      {{ t('restocking.success', { orderNumber: confirmation.order_number, days: confirmation.lead_time_days }) }}
      {{ formatDate(confirmation.expected_delivery) }}.
      <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const DEBOUNCE_MS = 300

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

    const budget = ref(5000)
    const items = ref([])
    const totalCost = ref(0)
    const remainingBudget = ref(0)
    const loading = ref(true)
    const error = ref(null)

    const submitting = ref(false)
    const submitError = ref(null)
    const confirmation = ref(null)

    let debounceTimer = null
    // Incremented per request so stale (out-of-order) responses can be ignored
    let requestId = 0

    const loadRecommendations = async () => {
      const myId = ++requestId
      loading.value = true
      error.value = null
      try {
        const data = await api.getRestockingRecommendations(budget.value)
        if (myId !== requestId) return
        items.value = data.items
        totalCost.value = data.total_cost
        remainingBudget.value = data.remaining_budget
      } catch (err) {
        if (myId !== requestId) return
        items.value = []
        error.value = t('restocking.loadError') + ': ' + err.message
      } finally {
        // Only the latest request controls the loading flag
        if (myId === requestId) loading.value = false
      }
    }

    // Debounce slider changes so dragging does not flood the API
    watch(budget, () => {
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, DEBOUNCE_MS)
    })

    const placeOrder = async () => {
      submitting.value = true
      submitError.value = null
      confirmation.value = null
      try {
        confirmation.value = await api.createRestockingOrder(budget.value)
      } catch (err) {
        submitError.value = err.response?.data?.detail || t('restocking.error')
      } finally {
        submitting.value = false
      }
    }

    const formatDate = (dateString) => {
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return ''
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return date.toLocaleDateString(locale, { year: 'numeric', month: 'short', day: 'numeric' })
    }

    onMounted(loadRecommendations)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      currentCurrency,
      translateProductName,
      formatCurrency,
      formatCurrencyWithDecimals,
      formatDate,
      budget,
      items,
      totalCost,
      remainingBudget,
      loading,
      error,
      submitting,
      submitError,
      confirmation,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-control {
  display: flex;
  /* On narrow screens the amount wraps onto its own line instead of overflowing */
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3) var(--space-6);
}

.budget-label {
  font-weight: 600;
  color: var(--color-text);
  white-space: nowrap;
}

.budget-slider {
  flex: 1 1 200px;
  min-width: 0;
  accent-color: var(--color-accent);
}

.budget-value {
  min-width: 100px;
  text-align: right;
  font-size: var(--text-lg);
  font-weight: 600;
  color: var(--color-text);
  font-variant-numeric: tabular-nums;
}

.empty-message {
  padding: var(--space-6);
  color: var(--color-text-muted);
  text-align: center;
}

.summary {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-4) var(--space-6);
  border-top: 1px solid var(--color-border);
  align-items: flex-end;
}

.summary-row {
  display: flex;
  gap: var(--space-6);
  color: var(--color-text-secondary);
}

.summary-row strong {
  color: var(--color-text);
  min-width: 100px;
  text-align: right;
}

.actions {
  margin-bottom: var(--space-4);
}

/* Visuals come from the shared .btn .btn-primary; only the disabled state is local */
.place-order-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.confirmation {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-left: 4px solid var(--color-success);
  border-radius: var(--radius-md);
  padding: var(--space-4) var(--space-6);
  color: var(--color-text);
}
</style>
