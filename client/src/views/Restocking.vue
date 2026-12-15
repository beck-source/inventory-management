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
        <label class="budget-label" for="restock-budget">{{ t('restocking.budgetLabel') }}</label>
        <div class="budget-value">{{ currencySymbol }}{{ budget.toLocaleString() }}</div>
        <!-- v-model.number updates the label live on `input`; the fetch only happens on `change` -->
        <input
          id="restock-budget"
          v-model.number="budget"
          type="range"
          class="budget-slider"
          min="0"
          step="1000"
          :max="sliderMax"
          @change="loadRecommendations"
        />
        <div class="budget-hint">{{ t('restocking.budgetHint') }}</div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.fullNeed') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ fullNeedCost.toLocaleString() }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.spent') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ spent.toLocaleString() }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ remaining.toLocaleString() }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendationsTitle') }} ({{ items.length }})</h3>
          <button
            type="button"
            class="place-order-btn"
            :disabled="items.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="orderMessage" :class="['order-message', orderMessageType]">{{ orderMessage }}</div>

        <div v-if="items.length === 0" class="empty-state">
          {{ fullNeedCost === 0 ? t('restocking.noPricedItems') : t('restocking.noRecommendations') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.forecastGap') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.lineCost') }}</th>
                <th>{{ t('restocking.table.cumulative') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in rows" :key="row.sku">
                <td><strong>{{ row.sku }}</strong></td>
                <td>{{ translateProductName(row.item_name) }}</td>
                <td>{{ row.forecast_gap }}</td>
                <td>{{ currencySymbol }}{{ row.unit_cost.toLocaleString() }}</td>
                <td>{{ row.quantity }}</td>
                <td>{{ currencySymbol }}{{ row.line_cost.toLocaleString() }}</td>
                <td><strong>{{ currencySymbol }}{{ row.cumulative.toLocaleString() }}</strong></td>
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

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const currencySymbol = computed(() => {
      return currentCurrency.value === 'JPY' ? '¥' : '$'
    })

    const loading = ref(true)
    const error = ref(null)
    const submitting = ref(false)
    const orderMessage = ref('')
    const orderMessageType = ref('success')

    const budget = ref(0)
    const fullNeedCost = ref(0)
    const spent = ref(0)
    const remaining = ref(0)
    const items = ref([])

    // Slider max: full_need_cost rounded UP to the next 1000 so the slider can
    // always reach a budget that covers every gap (step is 1000, so max must be a multiple).
    const sliderMax = computed(() => Math.ceil(fullNeedCost.value / 1000) * 1000)

    // Running total of line_cost in the server-provided (priority) order.
    const rows = computed(() => {
      let running = 0
      return items.value.map(item => {
        running += item.line_cost
        return { ...item, cumulative: running }
      })
    })

    const applyResponse = (data) => {
      fullNeedCost.value = data.full_need_cost
      spent.value = data.spent
      remaining.value = data.remaining
      items.value = data.items
    }

    // Guards against an older, slower response overwriting a newer one
    // when the user releases the slider several times quickly.
    let requestId = 0

    // Bound to the slider's `change` event, NOT `input`. `input` fires continuously
    // while dragging and would send a request per pixel of movement; `change` fires
    // once when the user releases the slider.
    const loadRecommendations = async () => {
      const current = ++requestId
      try {
        const data = await api.getRestockRecommendations(budget.value)
        if (current !== requestId) return
        applyResponse(data)
      } catch (err) {
        if (current !== requestId) return
        // Keep the previous list on screen; the initial load handles the full-page error state.
        console.error('Failed to load restock recommendations:', err)
      }
    }

    const loadInitial = async () => {
      try {
        loading.value = true
        error.value = null

        // budget=0 is only used to learn full_need_cost, which does not depend on budget.
        const probe = await api.getRestockRecommendations(0)
        applyResponse(probe)

        // Default slider value: 25% of full need, rounded DOWN to the nearest 1000
        // so it stays on a slider step and never exceeds the max.
        budget.value = Math.floor((probe.full_need_cost * 0.25) / 1000) * 1000

        if (budget.value > 0) {
          const data = await api.getRestockRecommendations(budget.value)
          applyResponse(data)
        }
      } catch (err) {
        error.value = 'Failed to load restock recommendations: ' + err.message
        console.error(err)
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (items.value.length === 0 || submitting.value) return
      submitting.value = true
      orderMessage.value = ''
      try {
        // Only sku and quantity are sent; the server recomputes prices.
        const order = await api.placeRestockOrder({
          items: items.value.map(i => ({ sku: i.sku, quantity: i.quantity }))
        })
        orderMessage.value = t('restocking.orderPlaced', {
          orderNumber: order.order_number,
          days: order.lead_time_days
        })
        orderMessageType.value = 'success'
        // Refetch for fresh state. The server does not change inventory on order,
        // so the list is expected to stay the same.
        await loadRecommendations()
      } catch (err) {
        console.error('Failed to place restock order:', err)
        orderMessage.value = t('restocking.orderFailed')
        orderMessageType.value = 'error'
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadInitial)

    return {
      t,
      currencySymbol,
      translateProductName,
      loading,
      error,
      submitting,
      orderMessage,
      orderMessageType,
      budget,
      fullNeedCost,
      spent,
      remaining,
      items,
      rows,
      sliderMax,
      loadRecommendations,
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
  color: #64748b;
  margin-bottom: 0.25rem;
}

.budget-value {
  font-size: 1.5rem;
  font-weight: 600;
  color: #0f172a;
  margin-bottom: 0.75rem;
}

.budget-slider {
  width: 100%;
}

.budget-hint {
  font-size: 0.813rem;
  color: #64748b;
  margin-top: 0.5rem;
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

.place-order-btn:disabled {
  background: #e2e8f0;
  color: #64748b;
  cursor: not-allowed;
}

.order-message {
  padding: 0.75rem 1rem;
  font-size: 0.875rem;
  border-bottom: 1px solid #e2e8f0;
}

.order-message.success {
  color: #166534;
}

.order-message.error {
  color: #b91c1c;
}

.empty-state {
  padding: 1.5rem;
  color: #64748b;
}
</style>
