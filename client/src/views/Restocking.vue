<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card budget-card">
      <div class="budget-row">
        <label for="budget-range" class="budget-label">{{ t('restocking.budget') }}</label>
        <strong class="budget-value">{{ currencySymbol }}{{ budget.toLocaleString() }}</strong>
      </div>
      <input
        id="budget-range"
        v-model.number="budget"
        type="range"
        min="0"
        max="10000"
        step="250"
        class="budget-slider"
      />
    </div>

    <div v-if="successMessage" class="success-message">{{ successMessage }}</div>
    <div v-if="submitError" class="error">{{ submitError }}</div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ totalCost.toLocaleString() }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ remainingBudget.toLocaleString() }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.longestLeadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { count: longestLeadTime }) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
          <button class="place-order-btn" :disabled="items.length === 0 || submitting" @click="placeOrder">
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>
        <div v-if="items.length === 0" class="empty-note">{{ t('restocking.noItems') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.sku') }}</th>
                <th>{{ t('restocking.name') }}</th>
                <th class="num">{{ t('restocking.quantity') }}</th>
                <th class="num">{{ t('restocking.unitCost') }}</th>
                <th class="num">{{ t('restocking.lineTotal') }}</th>
                <th class="num">{{ t('restocking.leadTimeDays') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td class="num">{{ item.quantity.toLocaleString() }}</td>
                <td class="num">{{ currencySymbol }}{{ item.unit_cost.toLocaleString() }}</td>
                <td class="num"><strong>{{ currencySymbol }}{{ item.line_total.toLocaleString() }}</strong></td>
                <td class="num"><span class="badge info">{{ item.lead_time_days }}</span></td>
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

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const currencySymbol = computed(() => {
      return currentCurrency.value === 'JPY' ? '¥' : '$'
    })

    const budget = ref(2500)
    const items = ref([])
    const totalCost = ref(0)
    const remainingBudget = ref(0)
    const loading = ref(true)
    const error = ref(null)
    const submitting = ref(false)
    const submitError = ref(null)
    const successMessage = ref(null)

    const longestLeadTime = computed(() => {
      return items.value.reduce((max, i) => Math.max(max, i.lead_time_days), 0)
    })

    // Sequence counter so a slow, stale response never overwrites a newer one
    let requestSeq = 0

    const loadRecommendations = async () => {
      const seq = ++requestSeq
      try {
        loading.value = true
        error.value = null
        const data = await api.getRestockRecommendations(budget.value)
        if (seq !== requestSeq) return
        items.value = data.items
        totalCost.value = data.total_cost
        remainingBudget.value = data.remaining_budget
      } catch (err) {
        if (seq !== requestSeq) return
        error.value = t('restocking.loadError')
        console.error('Load error:', err)
      } finally {
        if (seq === requestSeq) loading.value = false
      }
    }

    // Debounce slider changes (~250ms) with a plain timeout
    let debounceTimer = null
    watch(budget, () => {
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, 250)
    })

    const placeOrder = async () => {
      if (items.value.length === 0 || submitting.value) return
      try {
        submitting.value = true
        submitError.value = null
        successMessage.value = null
        // Server recomputes prices; send only sku and quantity
        const payload = items.value.map(i => ({ sku: i.sku, quantity: i.quantity }))
        const order = await api.createRestockOrder(payload)
        successMessage.value = t('restocking.orderSuccess', { orderNumber: order.order_number })
        await loadRecommendations()
      } catch (err) {
        submitError.value = t('restocking.orderError')
        console.error('Order error:', err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadRecommendations)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      budget,
      items,
      totalCost,
      remainingBudget,
      longestLeadTime,
      loading,
      error,
      submitting,
      submitError,
      successMessage,
      currencySymbol,
      translateProductName,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: 1.25rem 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.budget-label {
  color: #64748b;
  font-weight: 500;
}

.budget-value {
  font-size: 1.25rem;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
}

.num {
  text-align: right;
}

.empty-note {
  padding: 1rem 1.5rem;
  color: #64748b;
}

.place-order-btn {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1rem;
  font-weight: 500;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.success-message {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
  border-radius: 8px;
  padding: 0.75rem 1rem;
  margin-bottom: 1rem;
}
</style>
