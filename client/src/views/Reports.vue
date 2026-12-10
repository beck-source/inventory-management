<template>
  <div class="reports">
    <div class="page-header">
      <h2>{{ t('reports.title') }}</h2>
      <p>{{ t('reports.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('reports.loading') }}</div>
    <div v-else-if="error" class="error" role="alert">{{ error }}</div>
    <div v-else-if="isEmpty" class="loading">{{ t('reports.noData') }}</div>
    <div v-else>
      <!-- Quarterly Performance -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.quarterlyPerformance') }}</h3>
        </div>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('reports.table.quarter') }}</th>
                <th>{{ t('reports.table.totalOrders') }}</th>
                <th>{{ t('reports.table.totalRevenue') }}</th>
                <th>{{ t('reports.table.avgOrderValue') }}</th>
                <th>{{ t('reports.table.fulfillmentRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="q in quarterlyData" :key="q.quarter">
                <td>
                  <strong>{{ q.quarter }}</strong>
                </td>
                <td>{{ q.total_orders }}</td>
                <td>{{ formatMoney(q.total_revenue) }}</td>
                <td>{{ formatMoney(q.avg_order_value, 2) }}</td>
                <td>
                  <span :class="['badge', getFulfillmentClass(q.fulfillment_rate)]">
                    {{ formatPercent(q.fulfillment_rate) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Monthly Trends Chart -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.monthlyRevenueTrend') }}</h3>
        </div>
        <div class="chart-container">
          <div class="bar-chart" role="img" :aria-label="chartAriaLabel">
            <div v-for="m in monthlyRows" :key="m.month" class="bar-wrapper">
              <div class="bar-container">
                <div
                  class="bar"
                  :style="{ height: m.barHeight + 'px' }"
                  :title="m.barText"
                  aria-hidden="true"
                ></div>
                <span class="sr-only">{{ m.barText }}</span>
              </div>
              <div class="bar-label" aria-hidden="true">{{ m.label }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Month-over-Month Comparison -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.monthOverMonth') }}</h3>
        </div>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('reports.table.month') }}</th>
                <th>{{ t('reports.table.orders') }}</th>
                <th>{{ t('reports.table.revenue') }}</th>
                <th>{{ t('reports.table.change') }}</th>
                <th>{{ t('reports.table.growthRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="m in monthlyRows" :key="m.month">
                <td>
                  <strong>{{ m.label }}</strong>
                </td>
                <td>{{ m.order_count }}</td>
                <td>{{ formatMoney(m.revenue) }}</td>
                <td>
                  <span v-if="m.change !== null" :class="m.changeClass">{{ m.changeText }}</span>
                  <span v-else>-</span>
                </td>
                <td>
                  <span v-if="m.change !== null" :class="m.changeClass">{{ m.growthText }}</span>
                  <span v-else>-</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Summary Stats -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ revenueLabel }}</div>
          <div class="stat-value">{{ formatMoney(totalRevenue) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.avgMonthlyRevenue') }}</div>
          <div class="stat-value">{{ formatMoney(avgMonthlyRevenue) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ ordersLabel }}</div>
          <div class="stat-value">{{ totalOrders }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.bestQuarter') }}</div>
          <div class="stat-value">{{ bestQuarter }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const MONTH_KEYS = [
  'jan', 'feb', 'mar', 'apr', 'may', 'jun',
  'jul', 'aug', 'sep', 'oct', 'nov', 'dec'
]
const MAX_BAR_HEIGHT = 200

export default {
  name: 'Reports',
  setup() {
    const { t, currentCurrency } = useI18n()
    const { selectedPeriod, selectedLocation, selectedCategory, selectedStatus, getCurrentFilters } =
      useFilters()

    const loading = ref(true)
    const error = ref(null)
    const quarterlyData = ref([])
    const monthlyData = ref([])

    // Incremented per request so a slow, older response cannot overwrite a newer one
    let requestId = 0

    const loadData = async () => {
      const myRequest = ++requestId
      loading.value = true
      error.value = null
      try {
        const filters = getCurrentFilters()
        const [quarterly, monthly] = await Promise.all([
          api.getQuarterlyReports(filters),
          api.getMonthlyTrends(filters)
        ])
        if (myRequest !== requestId) return
        quarterlyData.value = quarterly
        monthlyData.value = monthly
      } catch (err) {
        if (myRequest !== requestId) return
        error.value = t('reports.loadError') + ': ' + err.message
        console.error('Failed to load reports:', err)
      } finally {
        // Only the latest request controls the loading flag
        if (myRequest === requestId) loading.value = false
      }
    }

    watch([selectedPeriod, selectedLocation, selectedCategory, selectedStatus], loadData)
    onMounted(loadData)

    // ---- Formatting helpers (money converts to JPY via currentCurrency) ----
    const formatMoney = (amount, decimals = 0) => {
      const value = Number(amount) || 0
      return decimals > 0
        ? formatCurrencyWithDecimals(value, currentCurrency.value, decimals)
        : formatCurrency(value, currentCurrency.value)
    }

    const formatPercent = (rate) => `${(Number(rate) || 0).toFixed(1)}%`

    // 'YYYY-MM' -> localized "Jan 2025" / "2025年1月"; invalid input is shown as-is
    const formatMonth = (monthStr) => {
      const match = /^(\d{4})-(0[1-9]|1[0-2])$/.exec(monthStr ?? '')
      if (!match) return monthStr == null ? '' : String(monthStr)
      return t('reports.monthFormat', {
        month: t(`months.${MONTH_KEYS[Number(match[2]) - 1]}`),
        year: match[1]
      })
    }

    const getFulfillmentClass = (rate) => {
      if (rate >= 90) return 'success'
      if (rate >= 75) return 'warning'
      return 'danger'
    }

    // ---- Derived data ----
    const maxRevenue = computed(() =>
      monthlyData.value.reduce((max, m) => Math.max(max, Number(m.revenue) || 0), 0)
    )

    // Rows with month-over-month change precomputed (labels follow the locale)
    const monthlyRows = computed(() =>
      monthlyData.value.map((m, i, arr) => {
        const revenue = Number(m.revenue) || 0
        const label = formatMonth(m.month)
        const row = {
          ...m,
          label,
          barHeight: maxRevenue.value > 0 ? (revenue / maxRevenue.value) * MAX_BAR_HEIGHT : 0,
          barText: t('reports.barLabel', { month: label, revenue: formatMoney(revenue) }),
          change: null,
          changeClass: '',
          changeText: '',
          growthText: ''
        }
        if (i > 0) {
          const previous = Number(arr[i - 1].revenue) || 0
          const change = revenue - previous
          const sign = change > 0 ? '+' : change < 0 ? '-' : ''
          row.change = change
          row.changeClass = change > 0 ? 'positive-change' : change < 0 ? 'negative-change' : ''
          row.changeText = sign + formatMoney(Math.abs(change), 2)
          if (previous === 0) {
            row.growthText = t('reports.notAvailable')
          } else {
            const rate = (change / previous) * 100
            row.growthText = (rate > 0 ? '+' : '') + rate.toFixed(1) + '%'
          }
        }
        return row
      })
    )

    const totalRevenue = computed(() =>
      monthlyData.value.reduce((sum, m) => sum + (Number(m.revenue) || 0), 0)
    )
    const avgMonthlyRevenue = computed(() =>
      monthlyData.value.length > 0 ? totalRevenue.value / monthlyData.value.length : 0
    )
    const totalOrders = computed(() =>
      monthlyData.value.reduce((sum, m) => sum + (Number(m.order_count) || 0), 0)
    )
    const bestQuarter = computed(() => {
      let best = null
      for (const q of quarterlyData.value) {
        if (best === null || q.total_revenue > best.total_revenue) best = q
      }
      return best && best.total_revenue > 0 ? best.quarter : '-'
    })

    const isEmpty = computed(
      () => quarterlyData.value.length === 0 && monthlyData.value.length === 0
    )

    // "YTD" is only accurate when no period filter narrows the range
    const periodActive = computed(() => selectedPeriod.value !== 'all')
    const revenueLabel = computed(() =>
      t(periodActive.value ? 'reports.stats.totalRevenue' : 'reports.stats.totalRevenueYtd')
    )
    const ordersLabel = computed(() =>
      t(periodActive.value ? 'reports.stats.totalOrders' : 'reports.stats.totalOrdersYtd')
    )

    const chartAriaLabel = computed(() => {
      const rows = monthlyRows.value
      if (rows.length === 0) return t('reports.monthlyRevenueTrend')
      return t('reports.chartLabel', {
        count: rows.length,
        first: rows[0].label,
        last: rows[rows.length - 1].label
      })
    })

    return {
      t,
      loading,
      error,
      quarterlyData,
      monthlyRows,
      isEmpty,
      totalRevenue,
      avgMonthlyRevenue,
      totalOrders,
      bestQuarter,
      revenueLabel,
      ordersLabel,
      chartAriaLabel,
      formatMoney,
      formatPercent,
      getFulfillmentClass
    }
  }
}
</script>

<style scoped>
.chart-container {
  padding: var(--space-5) var(--space-4);
  min-height: 300px;
}

.bar-chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  height: 250px;
  gap: var(--space-2);
}

.bar-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  max-width: 80px;
}

.bar-container {
  position: relative;
  height: 200px;
  display: flex;
  align-items: flex-end;
  width: 100%;
}

.bar {
  width: 100%;
  background: var(--signal);
  border-radius: var(--radius-badge) var(--radius-badge) 0 0;
  transition: background 0.2s;
}

.bar:hover {
  background: var(--signal-strong);
}

.bar-label {
  font-size: 12px;
  color: var(--ink-muted);
  text-align: center;
  transform: rotate(-45deg);
  white-space: nowrap;
  margin-top: var(--space-5);
}

/* Visually hidden text for screen readers */
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
}

.positive-change {
  color: #059669;
  font-weight: 600;
}

.negative-change {
  color: #dc2626;
  font-weight: 600;
}
</style>
