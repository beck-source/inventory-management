<template>
  <div class="restocking">
    <div class="page-header">
      <h2>Restocking</h2>
      <p>Recommended restock quantities based on demand forecasts and current inventory</p>
    </div>

    <div v-if="loading" class="loading">Loading...</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div v-if="orderMessage" :class="['notice', orderMessage.type]">{{ orderMessage.text }}</div>

      <div class="card budget-card">
        <div class="budget-row">
          <label for="budget" class="budget-label">Budget</label>
          <input
            id="budget"
            v-model.number="budget"
            type="range"
            min="0"
            max="150000"
            step="1000"
            class="budget-slider"
          />
          <span class="budget-value">{{ formatCurrency(budget) }}</span>
        </div>
        <div class="summary">
          <div class="summary-item">
            <div class="summary-label">Items selected</div>
            <div class="summary-value">{{ selectedItems.length }}</div>
          </div>
          <div class="summary-item">
            <div class="summary-label">Total cost</div>
            <div class="summary-value">{{ formatCurrency(totalCost) }}</div>
          </div>
          <div class="summary-item">
            <div class="summary-label">Remaining budget</div>
            <div :class="['summary-value', remainingBudget < 0 ? 'negative' : 'positive']">
              {{ formatCurrency(remainingBudget) }}
            </div>
          </div>
          <button
            class="place-order"
            :disabled="selectedItems.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? 'Placing order...' : 'Place Order' }}
          </button>
        </div>
      </div>

      <div v-if="recommendations.length === 0" class="empty">
        No restocking needed for the current filters.
      </div>
      <div v-else class="rec-grid">
        <label
          v-for="item in recommendations"
          :key="item.sku"
          :class="['rec-card', item.trend, { selected: isSelected(item.sku), disabled: isDisabled(item) }]"
        >
          <div class="rec-top">
            <input
              type="checkbox"
              :checked="isSelected(item.sku)"
              :disabled="isDisabled(item)"
              @change="toggle(item.sku)"
            />
            <div class="rec-title">
              <div class="rec-sku">{{ item.sku }}</div>
              <div class="rec-name">{{ item.name }}</div>
            </div>
            <span :class="['trend-indicator', item.trend]" :title="item.trend">
              {{ trendArrow(item.trend) }}
            </span>
          </div>
          <div class="rec-meta">{{ item.category }} &middot; {{ item.warehouse }}</div>
          <div class="rec-stats">
            <div><span class="stat-label">Current stock</span><strong>{{ item.current_inventory }}</strong></div>
            <div><span class="stat-label">Forecasted demand</span><strong>{{ item.forecasted_demand }}</strong></div>
            <div><span class="stat-label">Recommended qty</span><strong>{{ item.recommended_qty }}</strong></div>
          </div>
          <div class="rec-cost">
            {{ formatCurrency(item.unit_cost) }} &times; {{ item.recommended_qty }} =
            <strong>{{ formatCurrency(item.total_cost) }}</strong>
          </div>
        </label>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'

const TREND_WEIGHT = { increasing: 1.5, stable: 1, decreasing: 0.5 }

export default {
  name: 'Restocking',
  setup() {
    const loading = ref(true)
    const error = ref(null)
    const submitting = ref(false)
    const orderMessage = ref(null)
    const forecasts = ref([])
    const inventoryItems = ref([])
    const budget = ref(50000)
    const selectedSkus = ref([])

    const { selectedLocation, selectedCategory, getCurrentFilters } = useFilters()

    const recommendations = computed(() => {
      const bySku = new Map(inventoryItems.value.map(i => [i.sku, i]))
      const result = []
      for (const f of forecasts.value) {
        const inv = bySku.get(f.item_sku)
        if (!inv) continue // excluded by filters or unknown SKU
        const qty = Math.max(0, f.forecasted_demand - inv.quantity_on_hand)
        if (qty <= 0) continue
        const weight = TREND_WEIGHT[f.trend] ?? 1
        result.push({
          sku: f.item_sku,
          name: f.item_name,
          category: inv.category,
          warehouse: inv.warehouse,
          current_inventory: inv.quantity_on_hand,
          forecasted_demand: f.forecasted_demand,
          trend: f.trend,
          unit_cost: inv.unit_cost,
          recommended_qty: qty,
          total_cost: qty * inv.unit_cost,
          priority: qty * weight
        })
      }
      return result.sort((a, b) => b.priority - a.priority || a.total_cost - b.total_cost)
    })

    const selectedItems = computed(() =>
      recommendations.value.filter(i => selectedSkus.value.includes(i.sku))
    )
    const totalCost = computed(() => selectedItems.value.reduce((s, i) => s + i.total_cost, 0))
    const remainingBudget = computed(() => budget.value - totalCost.value)

    const isSelected = (sku) => selectedSkus.value.includes(sku)
    const isDisabled = (item) =>
      !isSelected(item.sku) && item.total_cost > remainingBudget.value

    const toggle = (sku) => {
      if (isSelected(sku)) {
        selectedSkus.value = selectedSkus.value.filter(s => s !== sku)
      } else {
        selectedSkus.value = [...selectedSkus.value, sku]
      }
    }

    // Lowering budget below current selection: drop lowest-priority items until it fits
    watch(budget, () => {
      if (totalCost.value <= budget.value) return
      const kept = []
      let sum = 0
      for (const item of selectedItems.value) {
        if (sum + item.total_cost <= budget.value) {
          kept.push(item.sku)
          sum += item.total_cost
        }
      }
      selectedSkus.value = kept
    })

    const trendArrow = (trend) => {
      if (trend === 'increasing') return '↑'
      if (trend === 'decreasing') return '↓'
      return '→'
    }

    const formatCurrency = (value) =>
      value.toLocaleString('en-US', { style: 'currency', currency: 'USD' })

    const loadData = async () => {
      try {
        loading.value = true
        error.value = null
        const filters = getCurrentFilters()
        const [forecastsData, inventoryData] = await Promise.all([
          api.getDemandForecasts(),
          api.getInventory({ warehouse: filters.warehouse, category: filters.category })
        ])
        forecasts.value = forecastsData
        inventoryItems.value = inventoryData
        selectedSkus.value = []
      } catch (err) {
        error.value = 'Failed to load restocking data: ' + err.message
        console.error('Load error:', err)
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (selectedItems.value.length === 0) return
      submitting.value = true
      orderMessage.value = null
      try {
        const payload = {
          items: selectedItems.value.map(i => ({
            sku: i.sku,
            name: i.name,
            quantity: i.recommended_qty,
            unit_cost: i.unit_cost
          })),
          total_cost: Math.round(totalCost.value * 100) / 100
        }
        const order = await api.createRestockingOrder(payload)
        orderMessage.value = {
          type: 'success',
          text: `Order ${order.id} submitted. Expected delivery: ${order.expected_delivery_date}.`
        }
        selectedSkus.value = []
        budget.value = 50000
      } catch (err) {
        orderMessage.value = {
          type: 'failure',
          text: 'Failed to place restocking order: ' + (err.response?.data?.detail || err.message)
        }
        console.error('Order error:', err)
      } finally {
        submitting.value = false
      }
    }

    watch([selectedLocation, selectedCategory], loadData)
    onMounted(loadData)

    return {
      loading,
      error,
      submitting,
      orderMessage,
      budget,
      recommendations,
      selectedItems,
      totalCost,
      remainingBudget,
      isSelected,
      isDisabled,
      toggle,
      trendArrow,
      formatCurrency,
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

.budget-row {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.budget-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-slider {
  flex: 1;
}

.budget-value {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
  min-width: 100px;
  text-align: right;
}

.summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 1rem;
  align-items: center;
}

.summary-label,
.stat-label {
  font-size: 0.813rem;
  color: #64748b;
}

.summary-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.summary-value.positive { color: #10b981; }
.summary-value.negative { color: #ef4444; }

.place-order {
  padding: 0.75rem 1.5rem;
  background: #3b82f6;
  color: white;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
}

.place-order:hover:not(:disabled) { background: #2563eb; }
.place-order:disabled { background: #cbd5e1; cursor: not-allowed; }

.notice {
  padding: 0.75rem 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  font-size: 0.875rem;
}

.notice.success { background: #d1fae5; color: #065f46; border: 1px solid #10b981; }
.notice.failure { background: #fee2e2; color: #991b1b; border: 1px solid #ef4444; }

.empty {
  text-align: center;
  color: #64748b;
  padding: 2rem;
}

.rec-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 1.5rem;
}

.rec-card {
  display: block;
  background: white;
  border: 1px solid #e2e8f0;
  border-left: 4px solid #3b82f6;
  border-radius: 10px;
  padding: 1.25rem;
  cursor: pointer;
  transition: all 0.2s ease;
}

.rec-card.increasing { border-left-color: #10b981; }
.rec-card.decreasing { border-left-color: #ef4444; }
.rec-card:hover { box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08); }
.rec-card.selected { background: #eff6ff; border-color: #3b82f6; }
.rec-card.disabled { opacity: 0.5; cursor: not-allowed; }

.rec-top {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.rec-title { flex: 1; min-width: 0; }
.rec-sku { font-weight: 700; color: #0f172a; }
.rec-name { font-size: 0.875rem; color: #475569; }

.trend-indicator {
  font-size: 1.5rem;
  font-weight: 700;
  color: #3b82f6;
}

.trend-indicator.increasing { color: #10b981; }
.trend-indicator.decreasing { color: #ef4444; }

.rec-meta {
  margin: 0.75rem 0;
  font-size: 0.813rem;
  color: #64748b;
}

.rec-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.5rem;
  padding: 0.75rem;
  background: #f8fafc;
  border-radius: 6px;
}

.rec-stats > div {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.rec-cost {
  margin-top: 0.75rem;
  font-size: 0.875rem;
  color: #475569;
}

@media (max-width: 640px) {
  .budget-row { flex-wrap: wrap; }
  .rec-grid { grid-template-columns: 1fr; }
}
</style>
