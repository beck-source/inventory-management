<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card budget-card">
      <div class="budget-row">
        <label class="budget-label" for="restock-budget">{{ t('restocking.budget') }}</label>
        <span class="budget-value">{{ formatMoney(budget, 0) }}</span>
      </div>
      <input
        id="restock-budget"
        v-model.number="budget"
        type="range"
        class="budget-slider"
        min="0"
        max="100000"
        step="500"
        :aria-valuetext="formatMoney(budget, 0)"
      />
      <div class="budget-scale">
        <span>{{ formatMoney(0, 0) }}</span>
        <span>{{ formatMoney(100000, 0) }}</span>
      </div>
    </div>

    <div v-if="submittedOrder" class="notice success" role="status">
      {{ t('restocking.orderSuccess', { orderNumber: submittedOrder.order_number, date: formatDate(submittedOrder.expected_delivery) }) }}
    </div>
    <div v-if="submitError" class="notice danger" role="alert">{{ submitError }}</div>

    <div v-if="error" class="error">{{ error }}</div>
    <div v-else-if="!recommendations" class="loading">{{ t('common.loading') }}</div>
    <div v-else>
      <div v-if="loading" class="updating">{{ t('restocking.updating') }}</div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.summary.totalCost') }}</div>
          <div class="stat-value">{{ formatMoney(recommendations.total_cost, 2) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.summary.remainingBudget') }}</div>
          <div class="stat-value">{{ formatMoney(recommendations.remaining_budget, 2) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.summary.leadTime') }}</div>
          <div class="stat-value">{{ formatLeadTime(recommendations.lead_time_days) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">
            {{ t('restocking.recommendations') }} ({{ t('restocking.itemsCount', { count: recommendations.recommendations.length }) }})
          </h3>
          <button
            type="button"
            class="place-order-btn"
            :disabled="!hasRecommendations || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="!hasRecommendations" class="empty-state">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table class="restock-table">
            <thead>
              <tr>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.forecastedDemand') }}</th>
                <th class="num">{{ t('restocking.table.onHand') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineCost') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in recommendations.recommendations" :key="item.sku">
                <td :data-label="t('restocking.table.name')" class="name-cell">{{ translateProductName(item.name) }}</td>
                <td :data-label="t('restocking.table.sku')">{{ item.sku }}</td>
                <td :data-label="t('restocking.table.trend')">
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td :data-label="t('restocking.table.forecastedDemand')" class="num">{{ formatNumber(item.forecasted_demand) }}</td>
                <td :data-label="t('restocking.table.onHand')" class="num">{{ formatNumber(item.on_hand) }}</td>
                <td :data-label="t('restocking.table.quantity')" class="num"><strong>{{ formatNumber(item.quantity) }}</strong></td>
                <td :data-label="t('restocking.table.unitCost')" class="num">{{ formatMoney(item.unit_cost, 2) }}</td>
                <td :data-label="t('restocking.table.lineCost')" class="num"><strong>{{ formatMoney(item.line_cost, 2) }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const DEBOUNCE_MS = 300
const DEFAULT_BUDGET = 10000

export default {
  name: 'Restocking',
  setup() {
    const { t, currentLocale, currentCurrency, translateProductName } = useI18n()

    const budget = ref(DEFAULT_BUDGET)
    const recommendations = ref(null)
    const loading = ref(false)
    const error = ref(null)
    const submitting = ref(false)
    const submitError = ref(null)
    const submittedOrder = ref(null)

    const hasRecommendations = computed(() =>
      !!recommendations.value && recommendations.value.recommendations.length > 0
    )

    // Request sequencing: only the latest request may update state
    let requestId = 0
    let debounceTimer = null

    const extractDetail = (err) => {
      const detail = err?.response?.data?.detail
      return typeof detail === 'string' ? detail : null
    }

    const fetchRecommendations = async () => {
      const id = ++requestId
      loading.value = true
      error.value = null
      try {
        const data = await api.getRestockRecommendations(budget.value)
        if (id !== requestId) return
        recommendations.value = data
      } catch (err) {
        if (id !== requestId) return
        recommendations.value = null
        error.value = extractDetail(err) || t('restocking.loadError')
        console.error('Failed to load restocking recommendations:', err)
      } finally {
        if (id === requestId) loading.value = false
      }
    }

    const scheduleFetch = () => {
      // Invalidate any in-flight request so its response cannot overwrite newer state
      requestId++
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(fetchRecommendations, DEBOUNCE_MS)
    }

    watch(budget, scheduleFetch)

    const placeOrder = async () => {
      if (!hasRecommendations.value || submitting.value) return

      submitting.value = true
      submitError.value = null
      submittedOrder.value = null
      try {
        submittedOrder.value = await api.createRestockOrder({
          budget: recommendations.value.budget,
          items: recommendations.value.recommendations.map(item => ({
            sku: item.sku,
            name: item.name,
            quantity: item.quantity,
            unit_cost: item.unit_cost
          }))
        })
        await fetchRecommendations()
      } catch (err) {
        submitError.value = extractDetail(err) || t('restocking.orderError')
        console.error('Failed to place restocking order:', err)
      } finally {
        submitting.value = false
      }
    }

    const formatMoney = (amount, decimals) => {
      return formatCurrencyWithDecimals(amount, currentCurrency.value, decimals)
    }

    const formatNumber = (value) => Number(value).toLocaleString()

    const formatLeadTime = (days) => {
      const value = Number(days)
      return Number.isFinite(value) ? value.toFixed(1) : '-'
    }

    const formatDate = (dateString) => {
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return '-'
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return date.toLocaleDateString(locale, {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    onMounted(fetchRecommendations)

    onUnmounted(() => {
      clearTimeout(debounceTimer)
      requestId++
    })

    return {
      t,
      budget,
      recommendations,
      loading,
      error,
      submitting,
      submitError,
      submittedOrder,
      hasRecommendations,
      placeOrder,
      formatMoney,
      formatNumber,
      formatLeadTime,
      formatDate,
      translateProductName
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: 16px 24px;
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 16px;
  margin-bottom: 8px;
}

.budget-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--color-text-muted);
}

.budget-value {
  font-size: 24px;
  font-weight: 600;
  line-height: 1.2;
  letter-spacing: -0.01em;
  color: var(--color-text);
  font-variant-numeric: tabular-nums;
}

.budget-slider {
  width: 100%;
  accent-color: var(--color-sidebar);
  cursor: pointer;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  color: var(--color-text-muted);
  margin-top: 4px;
}

.notice {
  padding: 12px 16px;
  border: 1px solid;
  border-radius: var(--radius-card);
  font-size: 14px;
  margin-bottom: 24px;
  overflow-wrap: anywhere;
}

.notice.success {
  background: var(--color-success-bg);
  border-color: var(--color-success-border);
  color: var(--color-success-text);
}

.notice.danger {
  background: var(--color-danger-bg);
  border-color: var(--color-danger-border);
  color: var(--color-danger-text);
}

.updating {
  font-size: 13px;
  color: var(--color-text-muted);
  margin-bottom: 8px;
}

.place-order-btn {
  height: 36px;
  padding: 0 16px;
  border: 1px solid var(--color-sidebar);
  border-radius: var(--radius-control);
  background: var(--color-sidebar);
  color: #ffffff;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
}

.place-order-btn:hover:not(:disabled) {
  background: var(--color-sidebar-hover);
  border-color: var(--color-sidebar-hover);
}

.place-order-btn:disabled {
  background: var(--color-border);
  border-color: var(--color-border);
  color: #94a3b8;
  cursor: not-allowed;
}

.restock-table {
  table-layout: fixed;
}

.restock-table th:first-child {
  width: 28%;
}

.restock-table .num {
  text-align: right;
  white-space: nowrap;
}

.restock-table .name-cell {
  font-weight: 500;
  color: var(--color-text);
  white-space: normal;
  overflow-wrap: anywhere;
}

@media (max-width: 767px) {
  .restock-table thead {
    display: none;
  }

  .restock-table,
  .restock-table tbody,
  .restock-table tr {
    display: block;
    width: 100%;
  }

  .restock-table tr {
    padding: 12px 24px;
    border-bottom: 1px solid var(--color-border-subtle);
  }

  .restock-table tr:last-child {
    border-bottom: none;
  }

  .restock-table td {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    padding: 4px 0;
    border-bottom: none;
    text-align: right;
  }

  .restock-table td:first-child,
  .restock-table td:last-child {
    padding-left: 0;
    padding-right: 0;
  }

  .restock-table td::before {
    content: attr(data-label);
    font-size: 13px;
    font-weight: 500;
    color: var(--color-text-muted);
    text-align: left;
  }

  .restock-table td.name-cell {
    display: block;
    text-align: left;
    font-size: 16px;
    padding-bottom: 8px;
  }

  .restock-table td.name-cell::before {
    display: none;
  }
}
</style>
