<template>
  <div class="restocking">
    <div class="page-header">
      <h2>Restocking</h2>
      <p>Choose a budget to get recommended reorder quantities, then place a restock order.</p>
    </div>

    <div class="card budget-card">
      <div class="card-header">
        <h3 class="card-title">Budget</h3>
        <span class="budget-readout">{{ formatCurrency(budget) }}</span>
      </div>
      <input
        v-model.number="budget"
        class="budget-slider"
        type="range"
        min="0"
        max="20000"
        step="100"
        aria-label="Restocking budget"
        @input="onBudgetInput"
      />
      <div class="slider-scale">
        <span>$0</span>
        <span>$20,000</span>
      </div>
    </div>

    <div v-if="error" class="error">{{ error }}</div>
    <div v-if="successMessage" class="success-message">{{ successMessage }}</div>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-label">Total Cost</div>
        <div class="stat-value">{{ formatCurrency(totalCost) }}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">Remaining Budget</div>
        <div class="stat-value">{{ formatCurrency(remainingBudget) }}</div>
      </div>
      <div class="stat-card info">
        <div class="stat-label">Delivery Lead Time</div>
        <div class="stat-value">{{ leadTimeDays }} days</div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">Recommendations ({{ items.length }})</h3>
        <button class="place-order-btn" :disabled="items.length === 0 || submitting || loading" @click="placeOrder">
          {{ submitting ? 'Placing Order...' : 'Place Order' }}
        </button>
      </div>
      <div v-if="loading && items.length === 0" class="loading">Loading...</div>
      <div v-else-if="items.length === 0" class="empty-state">
        No items can be restocked within this budget.
      </div>
      <div v-else class="table-container">
        <table>
          <thead>
            <tr>
              <th>SKU</th>
              <th>Name</th>
              <th>Trend</th>
              <th>Quantity</th>
              <th>Unit Cost</th>
              <th>Line Total</th>
              <th>Lead Time</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.sku">
              <td><strong>{{ item.sku }}</strong></td>
              <td>{{ item.name }}</td>
              <td><span :class="['badge', item.trend]">{{ item.trend }}</span></td>
              <td>{{ item.quantity }}</td>
              <td>{{ formatCurrency(item.unit_cost) }}</td>
              <td><strong>{{ formatCurrency(item.line_total) }}</strong></td>
              <td>{{ item.lead_time_days }} days</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'

export default {
  name: 'Restocking',
  setup() {
    const budget = ref(5000)
    const items = ref([])
    const totalCost = ref(0)
    const remainingBudget = ref(5000)
    const leadTimeDays = ref(0)
    const loading = ref(false)
    const submitting = ref(false)
    const error = ref(null)
    const successMessage = ref(null)

    let debounceTimer = null
    // Monotonic request counter: only the latest request may write state,
    // so a slow response for an old budget can't overwrite a newer one.
    let requestSeq = 0

    const formatCurrency = (value) => {
      return '$' + Number(value || 0).toLocaleString('en-US', { maximumFractionDigits: 2 })
    }

    const formatDate = (dateString) => {
      const d = new Date(dateString)
      if (isNaN(d.getTime())) return dateString
      return d.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' })
    }

    const loadRecommendations = async () => {
      const seq = ++requestSeq
      loading.value = true
      try {
        const data = await api.getRestockingRecommendations(budget.value)
        if (seq !== requestSeq) return // stale response, a newer request is in flight
        items.value = data.items
        totalCost.value = data.total_cost
        remainingBudget.value = data.remaining_budget
        leadTimeDays.value = data.lead_time_days
        error.value = null
      } catch (err) {
        if (seq !== requestSeq) return
        error.value = 'Failed to load recommendations: ' + (err.response?.data?.detail || err.message)
      } finally {
        if (seq === requestSeq) loading.value = false
      }
    }

    // Debounce slider drags (~250ms) so we only fetch once the user pauses.
    const onBudgetInput = () => {
      successMessage.value = null
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, 250)
    }

    const placeOrder = async () => {
      if (items.value.length === 0 || submitting.value) return
      submitting.value = true
      error.value = null
      successMessage.value = null
      try {
        const order = await api.createRestockOrder(
          budget.value,
          items.value.map(i => ({ sku: i.sku, quantity: i.quantity }))
        )
        successMessage.value = `Order ${order.id} placed. Expected delivery: ${formatDate(order.expected_delivery_date)}.`
        clearTimeout(debounceTimer)
        await loadRecommendations()
      } catch (err) {
        error.value = err.response?.data?.detail || err.message
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadRecommendations)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      budget,
      items,
      totalCost,
      remainingBudget,
      leadTimeDays,
      loading,
      submitting,
      error,
      successMessage,
      formatCurrency,
      onBudgetInput,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card {
  margin-bottom: 1.5rem;
}

.budget-readout {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: #64748b;
  margin-top: 0.5rem;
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
  background: #2563eb;
  border: 2px solid white;
  box-shadow: 0 1px 4px rgba(15, 23, 42, 0.3);
}

.budget-slider::-moz-range-thumb {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #2563eb;
  border: 2px solid white;
  box-shadow: 0 1px 4px rgba(15, 23, 42, 0.3);
}

.budget-slider:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 4px;
}

.place-order-btn {
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-weight: 600;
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

.success-message {
  background: #d1fae5;
  border: 1px solid #10b981;
  color: #065f46;
  border-radius: 8px;
  padding: 0.75rem 1rem;
  margin-bottom: 1.5rem;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}
</style>
