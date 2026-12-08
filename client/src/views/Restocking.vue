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
        <div class="budget-header">
          <label for="budget-slider" class="budget-label">{{ t('restocking.budget') }}</label>
          <span class="budget-value">{{ formatMoney(budget) }}</span>
        </div>
        <input
          id="budget-slider"
          v-model.number="budget"
          type="range"
          min="0"
          :max="maxBudget"
          step="500"
          class="budget-slider"
        />
        <div class="budget-scale">
          <span>{{ formatMoney(0) }}</span>
          <span>{{ formatMoney(maxBudget) }}</span>
        </div>
      </div>

      <div class="stats-grid summary-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.orderTotal') }}</div>
          <div class="stat-value">{{ formatMoney(selectedTotal) }}</div>
        </div>
        <div class="stat-card" :class="remaining < 0 ? 'danger' : 'success'">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatMoney(remaining) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.longestLead') }}</div>
          <div class="stat-value">{{ longestLead === null ? '-' : t('restocking.days', { count: longestLead }) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommended') }} ({{ recommended.length }})</h3>
        </div>

        <div v-if="recommended.length === 0" class="empty">{{ t('restocking.noRecommendations') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th class="col-check"></th>
                <th>{{ t('demand.table.itemName') }}</th>
                <th>{{ t('restocking.forecastDemand') }}</th>
                <th>{{ t('restocking.onHand') }}</th>
                <th>{{ t('restocking.shortfall') }}</th>
                <th>{{ t('restocking.unitCost') }}</th>
                <th>{{ t('restocking.lineCost') }}</th>
                <th>{{ t('restocking.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in recommended" :key="row.sku">
                <td class="col-check">
                  <input type="checkbox" :value="row.sku" v-model="checkedSkus" :aria-label="row.name" />
                </td>
                <td>
                  <strong>{{ translateProductName(row.name) }}</strong>
                  <div class="sku">{{ row.sku }}</div>
                </td>
                <td>{{ row.forecasted_demand }}</td>
                <td>{{ row.quantity_on_hand }}</td>
                <td><strong>{{ row.shortfall }}</strong></td>
                <td>{{ formatMoney(row.unit_cost) }}</td>
                <td><strong>{{ formatMoney(row.lineCost) }}</strong></td>
                <td>{{ row.lead_time_days == null ? '-' : t('restocking.days', { count: row.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="actions">
          <button class="place-btn" :disabled="checkedRows.length === 0 || submitting" @click="placeOrder">
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
          <span v-if="checkedRows.length === 0 && recommended.length > 0" class="hint">
            {{ t('restocking.selectAtLeastOne') }}
          </span>
        </div>
        <div v-if="successMessage" class="notice notice-success" role="status">{{ successMessage }}</div>
        <div v-if="submitError" class="notice notice-error" role="alert">{{ submitError }}</div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName } = useI18n()
    const { selectedLocation, selectedCategory, getCurrentFilters } = useFilters()

    const currencySymbol = computed(() => (currentCurrency.value === 'JPY' ? '¥' : '$'))
    const formatMoney = (value) => {
      const n = Number(value) || 0
      const sign = n < 0 ? '-' : ''
      return `${sign}${currencySymbol.value}${Math.abs(n).toLocaleString()}`
    }

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const inventoryItems = ref([])
    const budget = ref(0)
    const checkedSkus = ref([])
    const submitting = ref(false)
    const successMessage = ref('')
    const submitError = ref('')

    const candidates = computed(() => {
      const bySku = new Map(inventoryItems.value.map(i => [i.sku, i]))
      const result = []
      for (const f of forecasts.value) {
        const inv = bySku.get(f.item_sku)
        if (!inv) continue
        const shortfall = f.forecasted_demand - inv.quantity_on_hand
        if (shortfall > 0) {
          result.push({
            sku: inv.sku,
            name: inv.name,
            forecasted_demand: f.forecasted_demand,
            quantity_on_hand: inv.quantity_on_hand,
            shortfall,
            unit_cost: inv.unit_cost,
            lineCost: shortfall * inv.unit_cost,
            lead_time_days: inv.lead_time_days
          })
        }
      }
      return result
    })

    const maxBudget = computed(() => {
      const total = candidates.value.reduce((sum, c) => sum + c.lineCost, 0)
      return Math.max(500, Math.ceil(total / 500) * 500)
    })

    const recommended = computed(() => {
      const sorted = [...candidates.value].sort((a, b) => b.shortfall - a.shortfall)
      let left = Number(budget.value) || 0
      const picked = []
      for (const c of sorted) {
        if (c.lineCost <= left) {
          picked.push(c)
          left -= c.lineCost
        }
      }
      return picked
    })

    // Reset selection to all recommended rows whenever the recommendation changes
    watch(recommended, (rows) => {
      checkedSkus.value = rows.map(r => r.sku)
    }, { immediate: true })

    const checkedRows = computed(() => recommended.value.filter(r => checkedSkus.value.includes(r.sku)))
    const selectedTotal = computed(() => checkedRows.value.reduce((sum, r) => sum + r.lineCost, 0))
    const remaining = computed(() => (Number(budget.value) || 0) - selectedTotal.value)
    const longestLead = computed(() => {
      const leads = checkedRows.value.map(r => r.lead_time_days).filter(d => d != null)
      return leads.length ? Math.max(...leads) : null
    })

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
        // Default to half the max, snapped to the slider step (500) so the
        // slider position and the budget value always agree.
        budget.value = Math.round(maxBudget.value / 2 / 500) * 500
      } catch (err) {
        error.value = 'Failed to load restocking data: ' + err.message
        console.error('Restocking load error:', err)
      } finally {
        loading.value = false
      }
    }

    const formatDate = (dateString) => {
      const d = new Date(dateString)
      if (isNaN(d.getTime())) return dateString
      return d.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric', month: 'short', day: 'numeric'
      })
    }

    const placeOrder = async () => {
      if (checkedRows.value.length === 0 || submitting.value) return
      submitting.value = true
      successMessage.value = ''
      submitError.value = ''
      try {
        const order = await api.createRestockOrder({
          items: checkedRows.value.map(r => ({ sku: r.sku, quantity: r.shortfall })),
          budget: Number(budget.value)
        })
        successMessage.value = t('restocking.orderPlaced', {
          orderNumber: order.order_number,
          date: formatDate(order.expected_delivery)
        })
      } catch (err) {
        console.error('Restock order error:', err)
        submitError.value = t('restocking.orderFailed', {
          error: err.response?.data?.detail || err.message
        })
      } finally {
        submitting.value = false
      }
    }

    watch([selectedLocation, selectedCategory], () => {
      loadData()
    })

    onMounted(loadData)

    return {
      t,
      loading,
      error,
      budget,
      maxBudget,
      recommended,
      checkedSkus,
      checkedRows,
      selectedTotal,
      remaining,
      longestLead,
      submitting,
      successMessage,
      submitError,
      formatMoney,
      placeOrder,
      translateProductName
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 1rem;
}

.budget-label {
  font-weight: 600;
  color: #0f172a;
}

.budget-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #2563eb;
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

.budget-slider::-webkit-slider-runnable-track {
  height: 6px;
  border-radius: 3px;
  background: #e2e8f0;
}

.budget-slider::-moz-range-track {
  height: 6px;
  border-radius: 3px;
  background: #e2e8f0;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 20px;
  height: 20px;
  margin-top: -7px;
  border-radius: 50%;
  background: #3b82f6;
  border: 2px solid #ffffff;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.3);
}

.budget-slider::-moz-range-thumb {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #3b82f6;
  border: 2px solid #ffffff;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.3);
}

.budget-slider:hover::-webkit-slider-thumb {
  background: #2563eb;
}

.budget-slider:hover::-moz-range-thumb {
  background: #2563eb;
}

.budget-slider:focus-visible {
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.35);
}

.budget-scale {
  display: grid;
  grid-template-columns: 1fr 1fr;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.budget-scale span:last-child {
  text-align: right;
}

.summary-grid {
  grid-template-columns: repeat(3, 1fr);
}

.col-check {
  width: 40px;
}

.sku {
  font-size: 0.813rem;
  color: #64748b;
}

.empty {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.actions {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1rem 1.5rem;
  border-top: 1px solid #e2e8f0;
}

.place-btn {
  background: #3b82f6;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  padding: 0.625rem 1.25rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.place-btn:hover:not(:disabled) {
  background: #2563eb;
}

.place-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.hint {
  font-size: 0.875rem;
  color: #64748b;
}

.notice {
  margin: 0 1.5rem 1.5rem;
  padding: 0.75rem 1rem;
  border-radius: 6px;
  font-size: 0.875rem;
}

.notice-success {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
}

.notice-error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
}
</style>
