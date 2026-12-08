<template>
  <div class="restocking-container">
    <div class="page-header">
      <h2>Restocking</h2>
      <p>Recommend items to restock based on your budget and strategy</p>
    </div>

    <!-- Phase 1: Budget & Strategy Selection -->
    <section class="card phase-accent phase-1">
      <div class="card-header">
        <h3 class="card-title">Step 1: Set Budget &amp; Strategy</h3>
      </div>
      <div class="budget-section">
        <div class="budget-input">
          <label for="budget">Available Budget: <strong>${{ budget.toLocaleString() }}</strong></label>
          <input
            id="budget"
            v-model.number="budget"
            type="range"
            min="1000"
            max="50000"
            step="500"
            @change="generateRecommendations"
          >
          <div class="budget-labels">
            <span>$1,000</span>
            <span>$50,000</span>
          </div>
        </div>

        <div class="strategy-section">
          <label>Recommendation Strategy:</label>
          <div class="strategy-options">
            <label class="radio-label">
              <input
                v-model="selectedStrategy"
                type="radio"
                value="demand"
                @change="generateRecommendations"
              >
              <span class="radio-text">
                <strong>Demand-Based</strong>
                <span class="radio-desc">Prioritize high/increasing demand items</span>
              </span>
            </label>

            <label class="radio-label">
              <input
                v-model="selectedStrategy"
                type="radio"
                value="cost-efficient"
                @change="generateRecommendations"
              >
              <span class="radio-text">
                <strong>Cost-Efficient</strong>
                <span class="radio-desc">Lowest cost per unit restocked</span>
              </span>
            </label>

            <label class="radio-label">
              <input
                v-model="selectedStrategy"
                type="radio"
                value="risk-based"
                @change="generateRecommendations"
              >
              <span class="radio-text">
                <strong>Risk-Based</strong>
                <span class="radio-desc">Items most likely to stockout</span>
              </span>
            </label>
          </div>
        </div>
      </div>
    </section>

    <!-- Phase 2: View Recommendations -->
    <section class="card phase-accent phase-2" v-if="recommendations.length > 0">
      <div class="card-header">
        <h3 class="card-title">Step 2: Review Recommendations</h3>
      </div>

      <div class="recommendations-header">
        <div class="budget-indicator">
          <span class="budget-label">Budget Used:</span>
          <span class="budget-amount">${{ totalRecommendedCost.toLocaleString() }} / ${{ budget.toLocaleString() }}</span>
          <div class="budget-bar">
            <div class="budget-fill" :style="{ width: budgetPercentage + '%' }"></div>
          </div>
          <span class="budget-percent">{{ budgetPercentage }}%</span>
          <span v-if="budgetRemaining < 0" class="budget-warning">⚠️ Over budget by ${{ Math.abs(budgetRemaining).toLocaleString() }}</span>
        </div>
      </div>

      <div class="table-container">
        <table class="recommendations-table">
          <thead>
            <tr>
              <th class="col-checkbox"></th>
              <th class="col-sku">SKU</th>
              <th class="col-name">Item Name</th>
              <th class="col-current">Current Stock</th>
              <th class="col-forecast">Forecasted Demand</th>
              <th class="col-reorder">Recommended Qty</th>
              <th class="col-cost">Unit Cost</th>
              <th class="col-total">Total Cost</th>
              <th class="col-supplier">Recommended Supplier</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in recommendations" :key="item.id" class="recommendation-row">
              <td class="col-checkbox">
                <input
                  type="checkbox"
                  :checked="selectedItems.has(item.id)"
                  @change="toggleItemSelection(item)"
                >
              </td>
              <td class="col-sku"><strong>{{ item.sku }}</strong></td>
              <td class="col-name">{{ item.name }}</td>
              <td class="col-current">{{ item.quantity_on_hand }}</td>
              <td class="col-forecast">{{ item.forecasted_demand }}</td>
              <td class="col-reorder">{{ item.reorder_quantity }}</td>
              <td class="col-cost">${{ item.unit_cost.toFixed(2) }}</td>
              <td class="col-total"><strong>${{ (item.reorder_quantity * item.unit_cost).toFixed(2) }}</strong></td>
              <td class="col-supplier">{{ item.supplier || 'Standard' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Phase 2 Empty State -->
    <section class="card phase-accent empty-state" v-if="!loading && recommendations.length === 0 && !error">
      <div class="empty-message">
        <p>No recommendations available for this budget and strategy.</p>
        <p>Try adjusting your budget or selecting a different strategy.</p>
      </div>
    </section>

    <!-- Error State -->
    <section class="error" v-if="error">
      <strong>Error:</strong> {{ error }}
    </section>

    <!-- Loading State -->
    <div class="loading" v-if="loading">Loading recommendations...</div>

    <!-- Phase 3: Submit Order -->
    <section class="card phase-accent phase-3" v-if="recommendations.length > 0 || submittedOrders.length > 0">
      <div class="card-header">
        <h3 class="card-title">Step 3: Place Order</h3>
      </div>

      <div class="action-buttons">
        <button
          @click="submitOrder"
          class="btn btn-primary"
          :disabled="!canSubmitOrder"
        >
          Place Order ({{ selectedItems.size }} items)
        </button>
        <button
          @click="clearSelections"
          class="btn btn-secondary"
          v-if="selectedItems.size > 0"
        >
          Clear Selections
        </button>
      </div>

      <div v-if="submittedOrders.length > 0" class="submitted-orders">
        <h3>Submitted Orders (This Session)</h3>
        <div class="submitted-order" v-for="order in submittedOrders" :key="order.id">
          <div class="order-header">
            <span class="order-number"><strong>{{ order.id }}</strong></span>
            <span class="order-item">{{ order.item_sku }} - {{ order.item_name }}</span>
            <span class="order-qty">{{ order.quantity }} units</span>
            <span class="order-cost">${{ (order.quantity * order.unit_cost).toFixed(2) }}</span>
            <span class="order-status" :class="'status-' + (order.status || 'pending').toLowerCase()">
              {{ order.status || 'Pending' }}
            </span>
          </div>
          <div class="order-details">
            <div class="detail-group">
              <label>Supplier:</label>
              <span>{{ order.supplier_name || 'TBD' }}</span>
            </div>
            <div class="detail-group">
              <label>Expected Delivery:</label>
              <span>{{ formatDate(order.expected_delivery_date) }}</span>
            </div>
            <div class="detail-group">
              <label>Lead Time:</label>
              <span>{{ calculateDaysUntilDelivery(order.expected_delivery_date) }} days</span>
            </div>
            <div class="detail-group" v-if="order.notes">
              <label>Notes:</label>
              <span>{{ order.notes }}</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'

export default {
  name: 'Restocking',
  setup() {
    // Phase 1: Budget & Strategy
    const budget = ref(5000)
    const selectedStrategy = ref('demand')

    // Phase 2: Recommendations
    const recommendations = ref([])
    const selectedItems = ref(new Set())
    const loading = ref(false)
    const error = ref(null)

    // Phase 3: Submitted Orders
    const submittedOrders = ref([])

    // Computed properties
    const totalRecommendedCost = computed(() => {
      let total = 0
      selectedItems.value.forEach(itemId => {
        const item = recommendations.value.find(r => r.id === itemId)
        if (item) {
          total += item.reorder_quantity * item.unit_cost
        }
      })
      return total
    })

    const budgetRemaining = computed(() => {
      return budget.value - totalRecommendedCost.value
    })

    const budgetPercentage = computed(() => {
      if (budget.value === 0) return 0
      const percentage = (totalRecommendedCost.value / budget.value) * 100
      return Math.min(Math.round(percentage), 100)
    })

    const canSubmitOrder = computed(() => {
      return selectedItems.value.size > 0 && totalRecommendedCost.value <= budget.value
    })

    // Methods
    const generateRecommendations = async () => {
      loading.value = true
      error.value = null
      selectedItems.value.clear()

      try {
        // Fetch all necessary data
        const [demandData, inventoryData, backlogData] = await Promise.all([
          api.getDemandForecasts(),
          api.getInventory(),
          api.getBacklog()
        ])

        // Create a map of inventory by SKU for quick lookup
        const inventoryMap = {}
        inventoryData.forEach(item => {
          inventoryMap[item.sku] = item
        })

        // Create a map of backlog by SKU
        const backlogMap = {}
        backlogData.forEach(item => {
          backlogMap[item.item_sku] = item
        })

        // Combine demand with inventory data
        const combined = demandData.map(demand => {
          const inventoryItem = inventoryMap[demand.item_sku]
          const backlogItem = backlogMap[demand.item_sku]

          if (!inventoryItem) return null

          // Calculate reorder quantity
          const daysUntilStockout = inventoryItem.quantity_on_hand > 0
            ? (inventoryItem.quantity_on_hand / (demand.forecasted_demand / 30))
            : 0

          const reorderQty = Math.max(
            Math.ceil(demand.forecasted_demand - inventoryItem.quantity_on_hand),
            inventoryItem.reorder_point - inventoryItem.quantity_on_hand
          )

          // Calculate priority score based on strategy
          let score = 0
          if (selectedStrategy.value === 'demand') {
            // Higher demand with upward trend = higher score
            score = demand.forecasted_demand * 2
            if (demand.trend === 'increasing') score *= 1.5
          } else if (selectedStrategy.value === 'cost-efficient') {
            // Lower cost per unit = higher score (inverted)
            score = 1000 / (inventoryItem.unit_cost || 1)
          } else if (selectedStrategy.value === 'risk-based') {
            // Items close to stockout or with backlog = higher score
            score = daysUntilStockout > 0 ? (30 / Math.max(daysUntilStockout, 1)) : 100
            if (backlogItem) score += (backlogItem.days_delayed || 0) * 2
          }

          return {
            id: demand.id,
            sku: demand.item_sku,
            name: demand.item_name,
            quantity_on_hand: inventoryItem.quantity_on_hand,
            forecasted_demand: demand.forecasted_demand,
            reorder_quantity: reorderQty,
            unit_cost: inventoryItem.unit_cost,
            supplier: inventoryItem.warehouse === 'San Francisco' ? 'West Coast Supplies' : 'Central Distributors',
            score: score,
            daysUntilStockout: daysUntilStockout
          }
        }).filter(item => item !== null)

        // Sort by score and filter by budget
        combined.sort((a, b) => b.score - a.score)

        let accumulatedCost = 0
        const filtered = []
        for (const item of combined) {
          const itemCost = item.reorder_quantity * item.unit_cost
          if (accumulatedCost + itemCost <= budget.value) {
            filtered.push(item)
            accumulatedCost += itemCost
          }
        }

        recommendations.value = filtered
      } catch (err) {
        error.value = 'Failed to generate recommendations: ' + err.message
        console.error(err)
      } finally {
        loading.value = false
      }
    }

    const toggleItemSelection = (item) => {
      if (selectedItems.value.has(item.id)) {
        selectedItems.value.delete(item.id)
      } else {
        selectedItems.value.add(item.id)
      }
    }

    const clearSelections = () => {
      selectedItems.value.clear()
    }

    const submitOrder = async () => {
      if (!canSubmitOrder.value) return

      try {
        loading.value = true
        const selectedRecommendations = recommendations.value.filter(r =>
          selectedItems.value.has(r.id)
        )

        // Create purchase orders for each selected item
        const createdOrders = await Promise.all(
          selectedRecommendations.map(item => {
            const expectedDeliveryDate = new Date()
            expectedDeliveryDate.setDate(expectedDeliveryDate.getDate() + 14) // 14-day lead time

            const poData = {
              backlog_item_id: item.id,
              item_sku: item.sku,
              item_name: item.name,
              supplier_name: item.supplier,
              quantity: item.reorder_quantity,
              unit_cost: item.unit_cost,
              expected_delivery_date: expectedDeliveryDate.toISOString().split('T')[0],
              notes: `Restocking order for ${item.name} based on ${selectedStrategy.value} strategy`
            }

            return api.createPurchaseOrder(poData)
          })
        )

        // Add to submitted orders
        createdOrders.forEach(order => {
          submittedOrders.value.push(order)
        })

        // Clear selections and show success
        selectedItems.value.clear()
        alert(`Successfully placed ${createdOrders.length} purchase order(s)!`)

        // Reset for next order
        generateRecommendations()
      } catch (err) {
        error.value = 'Failed to submit orders: ' + err.message
        console.error(err)
      } finally {
        loading.value = false
      }
    }

    const formatDate = (dateString) => {
      if (!dateString) return 'TBD'
      try {
        const date = new Date(dateString)
        return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' })
      } catch {
        return dateString
      }
    }

    const calculateDaysUntilDelivery = (dateString) => {
      if (!dateString) return '?'
      try {
        const deliveryDate = new Date(dateString)
        const today = new Date()
        const days = Math.ceil((deliveryDate - today) / (1000 * 60 * 60 * 24))
        return Math.max(days, 0)
      } catch {
        return '?'
      }
    }

    // Lifecycle
    onMounted(() => {
      generateRecommendations()
    })

    return {
      // Phase 1
      budget,
      selectedStrategy,
      // Phase 2
      recommendations,
      selectedItems,
      loading,
      error,
      // Phase 3
      submittedOrders,
      // Computed
      totalRecommendedCost,
      budgetRemaining,
      budgetPercentage,
      canSubmitOrder,
      // Methods
      generateRecommendations,
      toggleItemSelection,
      clearSelections,
      submitOrder,
      formatDate,
      calculateDaysUntilDelivery
    }
  }
}
</script>

<style scoped>
.restocking-container {
  padding: 20px;
}

.page-header {
  margin-bottom: 1.5rem;
}

.page-header p {
  color: #64748b;
  margin: 0;
  font-size: 0.938rem;
}

/* Reuse the app's shared .card chrome for each step; add a thin accent
   border on the left to keep the step-1/2/3 color cue the page had before. */
.phase-accent {
  border-left-width: 4px;
  border-left-style: solid;
}

/* Phase 1: Budget & Strategy */
.phase-1 {
  border-left-color: #3b82f6;
}

.budget-section {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 30px;
}

.budget-input {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.budget-input label {
  font-weight: 600;
  color: #1e293b;
}

.budget-input input[type="range"] {
  width: 100%;
  height: 6px;
  border-radius: 3px;
  background: #e2e8f0;
  outline: none;
  -webkit-appearance: none;
}

.budget-input input[type="range"]::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #3b82f6;
  cursor: pointer;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

.budget-input input[type="range"]::-moz-range-thumb {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #3b82f6;
  cursor: pointer;
  border: none;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

.budget-labels {
  display: flex;
  justify-content: space-between;
  font-size: 0.85em;
  color: #64748b;
}

.strategy-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.strategy-section label {
  font-weight: 600;
  color: #1e293b;
}

.strategy-options {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.radio-label {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 12px;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
}

.radio-label:hover {
  border-color: #3b82f6;
  background: #f0f9ff;
}

.radio-label input[type="radio"] {
  margin-top: 2px;
  cursor: pointer;
  accent-color: #3b82f6;
}

.radio-text {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.radio-text strong {
  color: #1e293b;
}

.radio-desc {
  font-size: 0.9em;
  color: #64748b;
}

/* Phase 2: Recommendations */
.phase-2 {
  border-left-color: #10b981;
}

.recommendations-header {
  margin-bottom: 20px;
}

.budget-indicator {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #f8fafc;
  border-radius: 6px;
}

.budget-label {
  font-weight: 600;
  color: #475569;
}

.budget-amount {
  font-weight: bold;
  color: #0f172a;
}

.budget-bar {
  flex: 1;
  height: 8px;
  background: #e2e8f0;
  border-radius: 4px;
  overflow: hidden;
}

.budget-fill {
  height: 100%;
  background: linear-gradient(90deg, #10b981, #3b82f6);
  transition: width 0.3s ease;
}

.budget-percent {
  font-weight: 600;
  color: #0f172a;
  min-width: 40px;
  text-align: right;
}

.budget-warning {
  color: #dc2626;
  font-weight: 600;
}

/* Column widths only -- base table/th/td chrome comes from the
   app's shared global table styles (App.vue). */
.col-checkbox { width: 40px; }
.col-sku { width: 80px; }
.col-name { min-width: 150px; }
.col-current { width: 100px; }
.col-forecast { width: 120px; }
.col-reorder { width: 120px; }
.col-cost { width: 90px; }
.col-total { width: 100px; }
.col-supplier { min-width: 140px; }

.empty-state {
  border-left-color: #94a3b8;
  text-align: center;
  color: #64748b;
}

.empty-message {
  padding: 20px;
}

/* Phase 3: Submit Order */
.phase-3 {
  border-left-color: #8b5cf6;
}

.action-buttons {
  display: flex;
  gap: 12px;
  margin-bottom: 25px;
}

.btn {
  padding: 10px 20px;
  border: none;
  border-radius: 6px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 0.95em;
}

.btn-primary {
  background: linear-gradient(135deg, #8b5cf6, #7c3aed);
  color: white;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(139, 92, 246, 0.3);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-secondary {
  background: #e2e8f0;
  color: #1e293b;
}

.btn-secondary:hover {
  background: #cbd5e1;
  transform: translateY(-2px);
}

.submitted-orders {
  margin-top: 25px;
  padding-top: 20px;
  border-top: 2px solid #e2e8f0;
}

.submitted-orders h3 {
  color: #1e293b;
  margin: 0 0 15px 0;
}

.submitted-order {
  background: #f8fafc;
  border-left: 3px solid #8b5cf6;
  border-radius: 6px;
  margin-bottom: 12px;
  overflow: hidden;
}

.order-header {
  display: grid;
  grid-template-columns: auto 1fr auto auto auto auto;
  gap: 15px;
  padding: 12px;
  align-items: center;
  background: #f1f5f9;
  font-size: 0.9em;
}

.order-number {
  color: #8b5cf6;
}

.order-item {
  color: #1e293b;
}

.order-qty, .order-cost {
  color: #64748b;
}

.order-status {
  padding: 4px 10px;
  border-radius: 4px;
  font-weight: 600;
  font-size: 0.85em;
}

.status-pending {
  background: #fef3c7;
  color: #92400e;
}

.status-submitted {
  background: #dbeafe;
  color: #1e40af;
}

.order-details {
  padding: 12px;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 12px;
}

.detail-group {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.detail-group label {
  font-weight: 600;
  color: #64748b;
  font-size: 0.85em;
}

.detail-group span {
  color: #1e293b;
  font-size: 0.95em;
}

@media (max-width: 768px) {
  .budget-section {
    grid-template-columns: 1fr;
  }

  .order-header {
    grid-template-columns: 1fr;
    gap: 8px;
  }

  .recommendations-table {
    font-size: 0.85em;
  }

  .recommendations-table th,
  .recommendations-table td {
    padding: 8px;
  }
}
</style>
