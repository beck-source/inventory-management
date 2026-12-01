<template>
  <div class="restocking">
    <div class="page-header">
      <h2>Restocking Planner</h2>
      <p>Set your available budget to get recommendations from demand forecasts</p>
    </div>

    <!-- Budget Card -->
    <div class="card budget-card">
      <div class="budget-header">
        <div>
          <div class="card-label">Available Budget</div>
          <div class="budget-amount">${{ budget.toLocaleString() }}</div>
        </div>
        <div class="budget-meta" v-if="!orderSubmitted">
          <span class="budget-meta-item">
            <span class="dot dot-blue"></span>
            Selected: <strong>${{ totalSelectedCost.toLocaleString() }}</strong>
          </span>
          <span class="budget-meta-item">
            <span class="dot dot-green"></span>
            Remaining: <strong>${{ Math.max(0, budget - totalSelectedCost).toLocaleString() }}</strong>
          </span>
        </div>
      </div>
      <div class="slider-wrap">
        <input
          type="range"
          min="0"
          max="50000"
          step="500"
          v-model.number="budget"
          class="budget-slider"
          :style="{ '--pct': `${(budget / 50000) * 100}%` }"
        />
        <div class="slider-ticks">
          <span>$0</span>
          <span>$12,500</span>
          <span>$25,000</span>
          <span>$37,500</span>
          <span>$50,000</span>
        </div>
      </div>
      <div class="budget-bar-wrap" v-if="budget > 0 && !orderSubmitted">
        <div
          class="budget-bar-fill"
          :class="{ 'over-budget': totalSelectedCost > budget }"
          :style="{ width: `${Math.min(100, (totalSelectedCost / budget) * 100)}%` }"
        ></div>
      </div>
    </div>

    <!-- Success State -->
    <div v-if="orderSubmitted" class="card success-card">
      <div class="success-icon">&#10003;</div>
      <h3>Order Submitted Successfully</h3>
      <p>Order <strong>{{ submittedOrder.order_number }}</strong> has been placed for {{ submittedOrder.items.length }} item{{ submittedOrder.items.length !== 1 ? 's' : '' }}.</p>
      <p class="success-detail">
        Total value: <strong>${{ submittedOrder.total_cost.toLocaleString() }}</strong>
        &nbsp;&middot;&nbsp;
        Expected delivery: <strong>{{ formatDate(submittedOrder.expected_delivery) }}</strong>
        <span class="badge info">{{ submittedOrder.lead_time_days }}-day lead time</span>
      </p>
      <p class="success-hint">View this order in the <router-link to="/orders">Orders tab</router-link> under Submitted Restocking Orders.</p>
      <button @click="resetForm" class="btn btn-secondary">Plan Another Order</button>
    </div>

    <!-- Recommendations Table -->
    <div v-else class="card">
      <div class="card-header">
        <div>
          <h3 class="card-title">Recommended Items</h3>
          <p class="card-subtitle">
            {{ budget === 0 ? 'Set a budget above to see recommendations' : `${selectedSkus.size} of ${recommendations.length} items selected within budget` }}
          </p>
        </div>
        <div class="legend">
          <span class="badge increasing">Increasing</span>
          <span class="badge stable">Stable</span>
          <span class="badge decreasing">Decreasing</span>
        </div>
      </div>

      <div v-if="loading" class="loading">Loading recommendations...</div>
      <div v-else-if="error" class="error">{{ error }}</div>
      <div v-else>
        <div class="table-container">
          <table class="rec-table">
            <thead>
              <tr>
                <th class="col-check">
                  <input
                    type="checkbox"
                    :checked="allAffordableSelected"
                    :indeterminate.prop="someSelected"
                    @change="toggleAll"
                    title="Select all affordable items"
                  />
                </th>
                <th>Item</th>
                <th class="col-center">Trend</th>
                <th class="col-right">Qty Needed</th>
                <th class="col-right">Unit Cost</th>
                <th class="col-right">Total Cost</th>
                <th class="col-right">Status</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in recommendations"
                :key="item.sku"
                :class="{
                  'row-selected': selectedSkus.has(item.sku),
                  'row-unaffordable': !selectedSkus.has(item.sku) && item.total_cost > remainingBudget && budget > 0
                }"
                @click="toggleItem(item)"
              >
                <td class="col-check" @click.stop>
                  <input
                    type="checkbox"
                    :checked="selectedSkus.has(item.sku)"
                    :disabled="!selectedSkus.has(item.sku) && item.total_cost > remainingBudget && budget > 0"
                    @change="toggleItem(item)"
                  />
                </td>
                <td>
                  <div class="item-name">{{ item.name }}</div>
                  <div class="item-meta">{{ item.sku }} &middot; {{ item.warehouse }} &middot; {{ item.lead_time_days }}-day lead</div>
                </td>
                <td class="col-center">
                  <span :class="['badge', item.trend]">{{ item.trend }}</span>
                </td>
                <td class="col-right">{{ item.qty_needed.toLocaleString() }}</td>
                <td class="col-right">${{ item.unit_cost.toFixed(2) }}</td>
                <td class="col-right"><strong>${{ item.total_cost.toLocaleString() }}</strong></td>
                <td class="col-right">
                  <span v-if="selectedSkus.has(item.sku)" class="row-status selected-label">Selected</span>
                  <span v-else-if="item.total_cost > remainingBudget && budget > 0" class="row-status over-label">Over budget</span>
                  <span v-else class="row-status available-label">Available</span>
                </td>
              </tr>
            </tbody>
            <tfoot v-if="selectedSkus.size > 0">
              <tr class="totals-row">
                <td colspan="5" class="col-right totals-label">Selected Total</td>
                <td class="col-right"><strong>${{ totalSelectedCost.toLocaleString() }}</strong></td>
                <td></td>
              </tr>
            </tfoot>
          </table>
        </div>

        <div class="order-actions">
          <div class="order-summary" v-if="selectedSkus.size > 0">
            <strong>{{ selectedSkus.size }}</strong> item{{ selectedSkus.size !== 1 ? 's' : '' }} selected
            &nbsp;&middot;&nbsp;
            Total: <strong>${{ totalSelectedCost.toLocaleString() }}</strong>
            &nbsp;&middot;&nbsp;
            Delivery in <strong>{{ orderLeadTimeDays }} days</strong>
          </div>
          <div class="order-summary muted" v-else>Select items above to place an order</div>
          <button
            @click="placeOrder"
            :disabled="selectedSkus.size === 0 || submitting"
            class="btn btn-primary"
          >
            {{ submitting ? 'Submitting...' : `Place Order` }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'

export default {
  name: 'Restocking',
  setup() {
    const budget = ref(25000)
    const recommendations = ref([])
    const selectedSkus = ref(new Set())
    const loading = ref(true)
    const error = ref(null)
    const submitting = ref(false)
    const orderSubmitted = ref(false)
    const submittedOrder = ref(null)

    const totalSelectedCost = computed(() => {
      return recommendations.value
        .filter(item => selectedSkus.value.has(item.sku))
        .reduce((sum, item) => sum + item.total_cost, 0)
    })

    // An order arrives only when its slowest warehouse delivers, so show the largest lead time
    // among the selected items. Falls back to 0 when nothing is selected.
    const orderLeadTimeDays = computed(() => {
      return recommendations.value
        .filter(item => selectedSkus.value.has(item.sku))
        .reduce((max, item) => Math.max(max, item.lead_time_days), 0)
    })

    const remainingBudget = computed(() => {
      return Math.max(0, budget.value - totalSelectedCost.value)
    })

    const affordableItems = computed(() => {
      return recommendations.value.filter(item =>
        selectedSkus.value.has(item.sku) || item.total_cost <= remainingBudget.value
      )
    })

    const allAffordableSelected = computed(() => {
      const affordable = recommendations.value.filter(
        item => selectedSkus.value.has(item.sku) || item.total_cost <= remainingBudget.value
      )
      return affordable.length > 0 && affordable.every(item => selectedSkus.value.has(item.sku))
    })

    const someSelected = computed(() => {
      return selectedSkus.value.size > 0 && !allAffordableSelected.value
    })

    // Re-run greedy selection whenever budget or recommendations change
    const runGreedy = () => {
      const newSelected = new Set()
      let remaining = budget.value
      for (const item of recommendations.value) {
        if (item.total_cost <= remaining) {
          newSelected.add(item.sku)
          remaining -= item.total_cost
        }
      }
      selectedSkus.value = newSelected
    }

    watch(budget, runGreedy)

    const toggleItem = (item) => {
      const next = new Set(selectedSkus.value)
      if (next.has(item.sku)) {
        next.delete(item.sku)
      } else if (item.total_cost <= remainingBudget.value || budget.value === 0) {
        next.add(item.sku)
      }
      selectedSkus.value = next
    }

    const toggleAll = () => {
      if (allAffordableSelected.value) {
        selectedSkus.value = new Set()
      } else {
        runGreedy()
      }
    }

    const placeOrder = async () => {
      if (selectedSkus.value.size === 0) return
      submitting.value = true
      try {
        const items = recommendations.value
          .filter(item => selectedSkus.value.has(item.sku))
          .map(({ sku, name, warehouse, qty_needed, unit_cost, total_cost }) =>
            ({ sku, name, warehouse, qty_needed, unit_cost, total_cost })
          )
        const result = await api.submitRestockingOrder({
          items,
          total_cost: totalSelectedCost.value,
        })
        submittedOrder.value = result
        orderSubmitted.value = true
      } catch (err) {
        error.value = 'Failed to submit order: ' + err.message
      } finally {
        submitting.value = false
      }
    }

    const resetForm = () => {
      orderSubmitted.value = false
      submittedOrder.value = null
      runGreedy()
    }

    const formatDate = (dateString) => {
      return new Date(dateString).toLocaleDateString('en-US', {
        year: 'numeric', month: 'short', day: 'numeric'
      })
    }

    onMounted(async () => {
      try {
        recommendations.value = await api.getRestockingRecommendations()
        runGreedy()
      } catch (err) {
        error.value = 'Failed to load recommendations: ' + err.message
      } finally {
        loading.value = false
      }
    })

    return {
      budget,
      recommendations,
      selectedSkus,
      totalSelectedCost,
      orderLeadTimeDays,
      remainingBudget,
      allAffordableSelected,
      someSelected,
      loading,
      error,
      submitting,
      orderSubmitted,
      submittedOrder,
      toggleItem,
      toggleAll,
      placeOrder,
      resetForm,
      formatDate,
    }
  }
}
</script>

<style scoped>
.budget-card { margin-bottom: 1.5rem; }

.budget-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 1.25rem;
}

.card-label {
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-secondary);
  margin-bottom: 0.25rem;
}

.budget-amount {
  font-size: 2rem;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1;
}

.budget-meta {
  display: flex;
  gap: 1.5rem;
  align-items: center;
  font-size: 0.875rem;
  color: var(--text-secondary);
}

.budget-meta-item {
  display: flex;
  align-items: center;
  gap: 0.375rem;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.dot-blue  { background: var(--brand-light); }
.dot-green { background: var(--success); }

/* Slider */
.slider-wrap { margin-bottom: 0.75rem; }

.budget-slider {
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: 6px;
  border-radius: 3px;
  background: linear-gradient(to right, var(--brand-light) var(--pct, 50%), var(--border) var(--pct, 50%));
  outline: none;
  cursor: pointer;
  margin-bottom: 0.5rem;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--brand-light);
  border: 2px solid var(--surface);
  box-shadow: 0 1px 4px rgba(0,0,0,0.2);
  cursor: pointer;
}

.budget-slider::-moz-range-thumb {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--brand-light);
  border: 2px solid var(--surface);
  box-shadow: 0 1px 4px rgba(0,0,0,0.2);
  cursor: pointer;
}

.slider-ticks {
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
  color: var(--text-muted);
}

/* Budget bar */
.budget-bar-wrap {
  height: 4px;
  background: var(--border);
  border-radius: 2px;
  overflow: hidden;
  margin-top: 0.5rem;
}

.budget-bar-fill {
  height: 100%;
  background: var(--success);
  border-radius: 2px;
  transition: width 0.2s ease, background 0.2s ease;
}

.budget-bar-fill.over-budget { background: var(--danger); }

/* Table */
.rec-table {
  width: 100%;
  border-collapse: collapse;
}

.rec-table th {
  text-align: left;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-secondary);
  padding: 0.625rem 1rem;
  border-bottom: 1px solid var(--border);
  white-space: nowrap;
}

.rec-table td {
  padding: 0.75rem 1rem;
  border-bottom: 1px solid var(--bg);
  font-size: 0.875rem;
  vertical-align: middle;
  cursor: pointer;
}

.rec-table tbody tr:hover { background: var(--surface-alt); }
.rec-table tbody tr:last-child td { border-bottom: none; }

.row-selected td { background: var(--brand-subtle) !important; }
.row-unaffordable { opacity: 0.45; cursor: default; }
.row-unaffordable td { cursor: default; }

.col-check { width: 40px; text-align: center; }
.col-center { text-align: center; }
.col-right  { text-align: right; }

.item-name { font-weight: 500; color: var(--text-primary); }
.item-meta { font-size: 0.75rem; color: var(--text-muted); margin-top: 2px; }

/* Trend badges */
.badge {
  display: inline-block;
  padding: 0.125rem 0.625rem;
  border-radius: 9999px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: capitalize;
}

.badge.increasing { background: var(--success-bg); color: var(--success); }
.badge.stable     { background: var(--info-bg); color: var(--info); }
.badge.decreasing { background: var(--danger-bg); color: var(--danger); }
.badge.info       { background: var(--info-bg); color: var(--info); margin-left: 0.5rem; }

.totals-row td { padding: 0.625rem 1rem; border-top: 2px solid var(--border); }
.totals-label { color: var(--text-secondary); font-size: 0.875rem; }

/* Row status labels */
.row-status { font-size: 0.75rem; }
.selected-label  { color: var(--brand); font-weight: 600; }
.over-label      { color: var(--text-muted); }
.available-label { color: var(--success); }

/* Legend */
.legend { display: flex; gap: 0.5rem; align-items: center; }

.card-subtitle { font-size: 0.8125rem; color: var(--text-secondary); margin-top: 0.25rem; }

/* Actions bar */
.order-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem 1rem 0;
  border-top: 1px solid var(--border);
  margin-top: 0.5rem;
}

.order-summary { font-size: 0.875rem; color: var(--text-secondary); }
.order-summary.muted { color: var(--text-muted); }

.btn {
  padding: 0.5rem 1.25rem;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  border: none;
  transition: background 0.15s, opacity 0.15s;
}

.btn-primary {
  background: var(--brand);
  color: var(--surface);
}

.btn-primary:hover:not(:disabled) { background: var(--brand-hover); }
.btn-primary:disabled { opacity: 0.45; cursor: not-allowed; }

.btn-secondary {
  background: var(--bg);
  color: var(--text-secondary);
  border: 1px solid var(--border);
  margin-top: 1rem;
}

.btn-secondary:hover { background: var(--border); }

/* Success card */
.success-card {
  text-align: center;
  padding: 2.5rem;
}

.success-icon {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: var(--success-bg);
  color: var(--success);
  font-size: 1.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 1rem;
  font-weight: 700;
}

.success-card h3 { font-size: 1.25rem; margin-bottom: 0.5rem; color: var(--text-primary); }
.success-card p  { color: var(--text-secondary); margin-bottom: 0.5rem; font-size: 0.9375rem; }
.success-detail  { display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 0.25rem; }

.success-hint { font-size: 0.8125rem; margin-top: 0.75rem; }
.success-hint a { color: var(--brand); }

.loading { padding: 2rem; text-align: center; color: var(--text-secondary); }
.error   { padding: 2rem; text-align: center; color: var(--danger); }
</style>
