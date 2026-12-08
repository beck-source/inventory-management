<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card">
        <div class="budget-row">
          <label for="budget-slider" class="stat-label">{{ t('restocking.budget') }}</label>
          <span class="budget-value">{{ money(budget) }}</span>
        </div>
        <input
          id="budget-slider"
          v-model.number="budget"
          type="range"
          min="0"
          max="100000"
          step="500"
          class="budget-slider"
        />
      </div>

      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ money(budget) }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.totalSpend') }}</div>
          <div class="stat-value">{{ money(totalSpend) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ money(remainingBudget) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.itemsSelected') }}</div>
          <div class="stat-value">{{ selectedItems.length }}</div>
        </div>
      </div>

      <div v-if="submitSuccess" class="success-msg">{{ submitSuccess }}</div>
      <div v-if="submitError" class="error">{{ submitError }}</div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.title') }}</h3>
          <button
            class="place-order-btn"
            :disabled="selectedItems.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="rows.length === 0" class="empty">{{ t('restocking.noRecommendations') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.include') }}</th>
                <th>{{ t('restocking.sku') }}</th>
                <th>{{ t('restocking.name') }}</th>
                <th>{{ t('restocking.category') }}</th>
                <th>{{ t('restocking.trend') }}</th>
                <th class="num">{{ t('restocking.currentStock') }}</th>
                <th class="num">{{ t('restocking.forecastedDemand') }}</th>
                <th class="num">{{ t('restocking.recommendedQty') }}</th>
                <th class="num">{{ t('restocking.unitCost') }}</th>
                <th class="num">{{ t('restocking.lineCost') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in rows" :key="row.sku" :class="{ excluded: row.excluded }">
                <td>
                  <input
                    type="checkbox"
                    :checked="!row.excluded"
                    :aria-label="t('restocking.include') + ' ' + row.sku"
                    @change="toggleRow(row.sku)"
                  />
                </td>
                <td><strong>{{ row.sku }}</strong></td>
                <td>{{ row.name }}</td>
                <td>{{ row.category }}</td>
                <td>
                  <span :class="['badge', row.trend]">{{ t(`trends.${row.trend}`) }}</span>
                </td>
                <td class="num">{{ row.currentStock }}</td>
                <td class="num">{{ row.forecastedDemand }}</td>
                <td class="num">{{ row.excluded ? '-' : row.quantity }}</td>
                <td class="num">{{ money(row.unitCost) }}</td>
                <td class="num">{{ row.excluded ? '-' : money(row.lineCost) }}</td>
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
import { formatCurrency } from '../utils/currency'

const TREND_RANK = { increasing: 0, stable: 1, decreasing: 2 }

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const demand = ref([])
    const budget = ref(25000)
    const excludedSkus = ref(new Set())
    const submitting = ref(false)
    const submitSuccess = ref(null)
    const submitError = ref(null)

    const money = (amount) => formatCurrency(amount, currentCurrency.value)

    // Items that need restocking, ranked by trend then by largest shortfall.
    const candidates = computed(() => {
      return demand.value
        .map(d => ({
          sku: d.item_sku,
          name: d.item_name,
          category: d.category,
          trend: d.trend,
          currentStock: d.current_stock,
          forecastedDemand: d.forecasted_demand,
          unitCost: d.unit_cost,
          needed: Math.max(0, d.forecasted_demand - d.current_stock)
        }))
        .filter(c => c.needed > 0 && c.unitCost > 0)
        .sort((a, b) =>
          (TREND_RANK[a.trend] ?? 3) - (TREND_RANK[b.trend] ?? 3) || b.needed - a.needed
        )
    })

    // Greedy fill against the budget using ticked rows only, so unticking a
    // row frees its budget for lower-ranked items. Unticked rows stay listed.
    const rows = computed(() => {
      let remaining = budget.value
      const result = []
      for (const c of candidates.value) {
        if (excludedSkus.value.has(c.sku)) {
          result.push({ ...c, quantity: 0, lineCost: 0, excluded: true })
          continue
        }
        const quantity = Math.min(c.needed, Math.floor(remaining / c.unitCost))
        if (quantity <= 0) continue
        const lineCost = quantity * c.unitCost
        remaining -= lineCost
        result.push({ ...c, quantity, lineCost, excluded: false })
      }
      return result
    })

    const selectedItems = computed(() => rows.value.filter(r => !r.excluded))
    const totalSpend = computed(() => selectedItems.value.reduce((sum, r) => sum + r.lineCost, 0))
    const remainingBudget = computed(() => budget.value - totalSpend.value)

    const toggleRow = (sku) => {
      // Replace the Set so the ref triggers recomputation
      const next = new Set(excludedSkus.value)
      if (next.has(sku)) next.delete(sku)
      else next.add(sku)
      excludedSkus.value = next
    }

    const loadDemand = async () => {
      try {
        loading.value = true
        error.value = null
        demand.value = await api.getDemandForecasts()
      } catch (err) {
        error.value = t('restocking.loadFailed')
        console.error('Load error:', err)
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (selectedItems.value.length === 0 || submitting.value) return
      submitting.value = true
      submitSuccess.value = null
      submitError.value = null
      try {
        const order = await api.createRestockingOrder(
          selectedItems.value.map(r => ({ sku: r.sku, quantity: r.quantity }))
        )
        submitSuccess.value = t('restocking.orderSuccess', {
          orderNumber: order.order_number,
          days: order.lead_time_days
        })
      } catch (err) {
        submitError.value = err.response?.data?.detail || t('restocking.orderFailed')
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadDemand)

    return {
      t, loading, error, budget, rows, selectedItems, totalSpend, remainingBudget,
      submitting, submitSuccess, submitError, money, toggleRow, placeOrder
    }
  }
}
</script>

<style scoped>
.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.budget-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #2563eb;
}

.num {
  text-align: right;
}

tr.excluded td {
  color: #94a3b8;
}

.place-order-btn {
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.success-msg {
  background: #d1fae5;
  border: 1px solid #a7f3d0;
  color: #065f46;
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  font-size: 0.938rem;
}

.empty {
  text-align: center;
  padding: 2rem;
  color: #64748b;
}
</style>
