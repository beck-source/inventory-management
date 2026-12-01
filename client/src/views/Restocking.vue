<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card budget-card">
      <label class="budget-label" for="budget-slider">{{ t('restocking.budget') }}</label>
      <input
        id="budget-slider"
        v-model.number="budget"
        type="range"
        min="0"
        max="20000"
        step="100"
        class="budget-slider"
      />
      <span class="budget-readout">{{ currencySymbol }}{{ budget.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}</span>
    </div>

    <div v-if="error" class="error">{{ error }}</div>
    <div v-if="message" :class="['message', message.type]">{{ message.text }}</div>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-label">{{ t('restocking.totalCost') }}</div>
        <div class="stat-value">{{ currencySymbol }}{{ totalCost.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
        <div class="stat-value">{{ currencySymbol }}{{ remainingBudget.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">{{ t('restocking.leadTime') }}</div>
        <div class="stat-value">{{ t('restocking.days', { count: leadTimeDays }) }}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.title') }} ({{ items.length }})</h3>
        <button class="place-order-btn" :disabled="items.length === 0 || placing" @click="placeOrder">
          {{ placing ? t('restocking.placing') : t('restocking.placeOrder') }}
        </button>
      </div>
      <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="items.length === 0" class="empty-state">{{ t('restocking.noItems') }}</div>
      <div v-else class="table-container">
        <table>
          <thead>
            <tr>
              <th>{{ t('restocking.table.sku') }}</th>
              <th>{{ t('restocking.table.name') }}</th>
              <th class="num">{{ t('restocking.table.onHand') }}</th>
              <th class="num">{{ t('restocking.table.forecast') }}</th>
              <th class="num">{{ t('restocking.table.quantity') }}</th>
              <th class="num">{{ t('restocking.table.unitCost') }}</th>
              <th class="num">{{ t('restocking.table.lineCost') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.sku">
              <td><strong>{{ item.sku }}</strong></td>
              <td>{{ translateProductName(item.name) }}</td>
              <td class="num">{{ item.quantity_on_hand }}</td>
              <td class="num">{{ item.forecasted_demand }}</td>
              <td class="num">{{ item.quantity }}</td>
              <td class="num">{{ currencySymbol }}{{ item.unit_cost.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}</td>
              <td class="num"><strong>{{ currencySymbol }}{{ item.line_cost.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}</strong></td>
            </tr>
          </tbody>
        </table>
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
    const currencySymbol = computed(() => (currentCurrency.value === 'JPY' ? '¥' : '$'))

    const budget = ref(5000)
    const items = ref([])
    const totalCost = ref(0)
    const remainingBudget = ref(0)
    const leadTimeDays = ref(0)
    const loading = ref(false)
    const placing = ref(false)
    const error = ref(null)
    const message = ref(null)

    let timer = null
    let requestId = 0

    const loadRecommendations = async () => {
      const id = ++requestId
      loading.value = true
      error.value = null
      try {
        const data = await api.getRestockRecommendations(budget.value)
        if (id !== requestId) return
        items.value = data.items
        totalCost.value = data.total_cost
        remainingBudget.value = data.remaining_budget
        leadTimeDays.value = data.lead_time_days
      } catch (err) {
        if (id !== requestId) return
        error.value = t('restocking.loadError') + ': ' + err.message
      } finally {
        if (id === requestId) loading.value = false
      }
    }

    watch(budget, () => {
      clearTimeout(timer)
      timer = setTimeout(loadRecommendations, 300)
    })

    const placeOrder = async () => {
      placing.value = true
      message.value = null
      try {
        const order = await api.placeRestockOrder({
          budget: budget.value,
          items: items.value.map(i => ({ sku: i.sku, quantity: i.quantity, unit_cost: i.unit_cost }))
        })
        message.value = { type: 'success', text: t('restocking.orderSuccess', { number: order.order_number }) }
        await loadRecommendations()
      } catch (err) {
        const detail = err.response && err.response.data && err.response.data.detail
        message.value = {
          type: 'error',
          text: t('restocking.orderError') + (typeof detail === 'string' ? ': ' + detail : '')
        }
      } finally {
        placing.value = false
      }
    }

    onMounted(loadRecommendations)
    onBeforeUnmount(() => clearTimeout(timer))

    return {
      t, currencySymbol, translateProductName,
      budget, items, totalCost, remainingBudget, leadTimeDays,
      loading, placing, error, message, placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1rem 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-label {
  font-weight: 600;
  color: #0f172a;
}

.budget-slider {
  flex: 1;
}

.budget-readout {
  min-width: 90px;
  text-align: right;
  font-weight: 600;
  color: #0f172a;
}

.num {
  text-align: right;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.place-order-btn {
  padding: 0.5rem 1rem;
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  font-weight: 500;
  cursor: pointer;
}

.place-order-btn:disabled {
  background: #e2e8f0;
  color: #64748b;
  cursor: not-allowed;
}

.message {
  padding: 0.75rem 1rem;
  border-radius: 6px;
  margin-bottom: 1rem;
  border: 1px solid;
}

.message.success {
  background: #f0fdf4;
  color: #166534;
  border-color: #bbf7d0;
}

.message.error {
  background: #fef2f2;
  color: #991b1b;
  border-color: #fecaca;
}
</style>
