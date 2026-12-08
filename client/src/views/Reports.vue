<template>
  <div class="reports">
    <div class="page-header">
      <h2>{{ t('reports.title') }}</h2>
      <p>{{ t('reports.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <!-- Quarterly Performance -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.quarterly.title') }}</h3>
        </div>
        <div v-if="quarterlyData.length === 0" class="empty-state">{{ t('common.noData') }}</div>
        <div v-else class="table-container">
          <table class="reports-table">
            <thead>
              <tr>
                <th>{{ t('reports.quarterly.quarter') }}</th>
                <th>{{ t('reports.quarterly.totalOrders') }}</th>
                <th>{{ t('reports.quarterly.totalRevenue') }}</th>
                <th>{{ t('reports.quarterly.avgOrderValue') }}</th>
                <th>{{ t('reports.quarterly.fulfillmentRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="q in quarterlyData" :key="q.quarter">
                <td><strong>{{ formatQuarter(q.quarter) }}</strong></td>
                <td>{{ q.total_orders }}</td>
                <td>{{ formatMoney(q.total_revenue) }}</td>
                <td>{{ formatMoney(q.avg_order_value) }}</td>
                <td>
                  <span :class="getFulfillmentClass(q.fulfillment_rate)">
                    {{ q.fulfillment_rate }}%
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
          <h3 class="card-title">{{ t('reports.monthlyTrend.title') }}</h3>
        </div>
        <div v-if="monthlyData.length === 0" class="empty-state">{{ t('common.noData') }}</div>
        <div v-else class="chart-container">
          <div class="bar-chart" role="img" :aria-label="t('reports.monthlyTrend.title')">
            <div v-for="month in monthlyData" :key="month.month" class="bar-wrapper">
              <div class="bar-container">
                <div
                  class="bar"
                  :style="{ height: getBarHeight(month.revenue) + 'px' }"
                  :title="formatMoney(month.revenue)"
                ></div>
              </div>
              <div class="bar-label">{{ formatMonth(month.month) }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Month-over-Month Comparison -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.momAnalysis.title') }}</h3>
        </div>
        <div v-if="monthOverMonthRows.length === 0" class="empty-state">{{ t('common.noData') }}</div>
        <div v-else class="table-container">
          <table class="reports-table">
            <thead>
              <tr>
                <th>{{ t('reports.momAnalysis.month') }}</th>
                <th>{{ t('reports.momAnalysis.orders') }}</th>
                <th>{{ t('reports.momAnalysis.revenue') }}</th>
                <th>{{ t('reports.momAnalysis.change') }}</th>
                <th>{{ t('reports.momAnalysis.growthRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in monthOverMonthRows" :key="row.month.month">
                <td><strong>{{ formatMonth(row.month.month) }}</strong></td>
                <td>{{ row.month.order_count }}</td>
                <td>{{ formatMoney(row.month.revenue) }}</td>
                <td>
                  <span v-if="row.previous" :class="getChangeClass(row.month.revenue, row.previous.revenue)">
                    {{ getChangeValue(row.month.revenue, row.previous.revenue) }}
                  </span>
                  <span v-else>-</span>
                </td>
                <td>
                  <span v-if="row.previous" :class="getChangeClass(row.month.revenue, row.previous.revenue)">
                    {{ getGrowthRate(row.month.revenue, row.previous.revenue) }}
                  </span>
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
          <div class="stat-label">{{ t('reports.stats.totalRevenue') }}</div>
          <div class="stat-value">{{ formatMoney(totalRevenue) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.avgMonthlyRevenue') }}</div>
          <div class="stat-value">{{ formatMoney(avgMonthlyRevenue) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.totalOrders') }}</div>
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
import { formatCurrencyWithDecimals } from '../utils/currency'

// Short month keys under `months.*` in the locale files, indexed by month number - 1
const MONTH_KEYS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']

// Coerce API values to a finite number so one bad field cannot throw or render NaN
const toNumber = (value) => {
  const n = Number(value)
  return Number.isFinite(n) ? n : 0
}

export default {
  name: 'Reports',
  setup() {
    const { t, currentCurrency } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const quarterlyData = ref([])
    const monthlyData = ref([])

    // Use shared filters
    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      getCurrentFilters
    } = useFilters()

    // Incremented on every load; a response may only write state if it is still the latest,
    // otherwise a slow request from an old filter selection could overwrite newer data.
    let latestRequestId = 0

    const loadData = async () => {
      const requestId = ++latestRequestId
      try {
        loading.value = true
        error.value = null
        const filters = getCurrentFilters()
        const [quarterly, monthly] = await Promise.all([
          api.getQuarterlyReports(filters),
          api.getMonthlyTrends(filters)
        ])
        if (requestId !== latestRequestId) return
        // Guard against a non-array payload so computeds can safely reduce over it
        quarterlyData.value = Array.isArray(quarterly) ? quarterly : []
        monthlyData.value = Array.isArray(monthly) ? monthly : []
      } catch (err) {
        if (requestId !== latestRequestId) return
        error.value = t('reports.loadError') + ': ' + err.message
        console.error('Load error:', err)
      } finally {
        // Only the latest request clears the loading flag, so a stale one cannot hide the spinner early
        if (requestId === latestRequestId) {
          loading.value = false
        }
      }
    }

    // Reload when any global filter changes
    watch([selectedPeriod, selectedLocation, selectedCategory, selectedStatus], () => {
      loadData()
    })

    // Amounts arrive in USD; this converts to the active currency
    const formatMoney = (amount) => formatCurrencyWithDecimals(toNumber(amount), currentCurrency.value, 2)

    // Derived summary stats
    const totalRevenue = computed(() =>
      monthlyData.value.reduce((sum, m) => sum + toNumber(m.revenue), 0)
    )

    const avgMonthlyRevenue = computed(() =>
      monthlyData.value.length > 0 ? totalRevenue.value / monthlyData.value.length : 0
    )

    const totalOrders = computed(() =>
      monthlyData.value.reduce((sum, m) => sum + toNumber(m.order_count), 0)
    )

    // Highest-revenue quarter; the strict `>` against a null start means a list with
    // no positive revenue yields no best quarter (shown as a dash)
    const bestQuarter = computed(() => {
      const best = quarterlyData.value.reduce(
        (top, q) => (toNumber(q.total_revenue) > (top ? toNumber(top.total_revenue) : 0) ? q : top),
        null
      )
      return best ? formatQuarter(best.quarter) : '-'
    })

    // Computed once so each bar does not rescan all months on every render
    const maxRevenue = computed(() =>
      monthlyData.value.reduce((max, m) => Math.max(max, toNumber(m.revenue)), 0)
    )

    // Pair each month with the one before it (null for the first). The previous row is read
    // from the accumulator, so there is no index lookup into monthlyData.
    const monthOverMonthRows = computed(() =>
      monthlyData.value.reduce((rows, month) => {
        const previous = rows.length > 0 ? rows[rows.length - 1].month : null
        rows.push({ month, previous })
        return rows
      }, [])
    )

    // 'YYYY-MM' -> localized 'Mon YYYY'. Anything malformed is returned as-is
    // (or a dash if missing) rather than throwing.
    const formatMonth = (monthStr) => {
      if (typeof monthStr !== 'string') return '-'
      const match = /^(\d{4})-(\d{2})$/.exec(monthStr)
      const key = match ? MONTH_KEYS[Number(match[2]) - 1] : undefined
      if (!key) return monthStr
      return t('reports.monthLabel', { month: t(`months.${key}`), year: match[1] })
    }

    // API quarters look like 'Q1-2025'; fall back to the raw string if the format differs
    const formatQuarter = (quarterStr) => {
      if (typeof quarterStr !== 'string') return '-'
      const match = /^Q([1-4])-(\d{4})$/.exec(quarterStr)
      if (!match) return quarterStr
      return t('reports.quarterLabel', { quarter: match[1], year: match[2] })
    }

    // Max bar height is 200px (matches .bar-container)
    const getBarHeight = (revenue) => {
      if (maxRevenue.value === 0) return 0
      return (toNumber(revenue) / maxRevenue.value) * 200
    }

    const getFulfillmentClass = (rate) => {
      if (rate >= 90) {
        return 'badge success'
      } else if (rate >= 75) {
        return 'badge warning'
      } else {
        return 'badge danger'
      }
    }

    // Keeps the explicit +/- sign; the absolute value is formatted so the currency symbol
    // follows the sign (e.g. '-$1,200.00') instead of ending up as '$-1,200.00'
    const getChangeValue = (current, previous) => {
      const change = toNumber(current) - toNumber(previous)
      if (change > 0) {
        return '+' + formatMoney(change)
      } else if (change < 0) {
        return '-' + formatMoney(Math.abs(change))
      }
      return formatMoney(0)
    }

    const getChangeClass = (current, previous) => {
      const change = toNumber(current) - toNumber(previous)
      if (change > 0) {
        return 'positive-change'
      } else if (change < 0) {
        return 'negative-change'
      }
      return ''
    }

    const getGrowthRate = (current, previous) => {
      const prev = toNumber(previous)
      // Growth from a zero base is undefined
      if (prev === 0) {
        return t('reports.momAnalysis.notAvailable')
      }
      const rate = ((toNumber(current) - prev) / prev) * 100
      const sign = rate > 0 ? '+' : ''
      return sign + rate.toFixed(1) + '%'
    }

    onMounted(() => {
      loadData()
    })

    return {
      t,
      loading,
      error,
      quarterlyData,
      monthlyData,
      monthOverMonthRows,
      totalRevenue,
      avgMonthlyRevenue,
      totalOrders,
      bestQuarter,
      formatMoney,
      formatMonth,
      formatQuarter,
      getBarHeight,
      getFulfillmentClass,
      getChangeValue,
      getChangeClass,
      getGrowthRate
    }
  }
}
</script>

<style scoped>
.reports {
  padding: 0;
}

.card {
  background: white;
  border-radius: 12px;
  padding: 1.5rem;
  margin-bottom: 1.5rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.card-header {
  margin-bottom: 1.5rem;
}

.card-title {
  font-size: 1.25rem;
  font-weight: 600;
  color: #0f172a;
  margin: 0;
}

.reports-table {
  width: 100%;
  border-collapse: collapse;
}

.reports-table th {
  background: #f8fafc;
  padding: 0.75rem;
  text-align: left;
  font-weight: 600;
  color: #64748b;
  border-bottom: 2px solid #e2e8f0;
}

.reports-table td {
  padding: 0.75rem;
  border-bottom: 1px solid #e2e8f0;
}

.reports-table tr:hover {
  background: #f8fafc;
}

.chart-container {
  padding: 2rem 1rem;
  min-height: 300px;
}

.bar-chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  height: 250px;
  gap: 0.5rem;
}

.bar-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  max-width: 80px;
}

.bar-container {
  height: 200px;
  display: flex;
  align-items: flex-end;
  width: 100%;
}

.bar {
  width: 100%;
  background: linear-gradient(to top, #3b82f6, #60a5fa);
  border-radius: 4px 4px 0 0;
  transition: all 0.3s;
  cursor: pointer;
}

.bar:hover {
  background: linear-gradient(to top, #2563eb, #3b82f6);
}

.bar-label {
  margin-top: 0.5rem;
  font-size: 0.75rem;
  color: #64748b;
  text-align: center;
  transform: rotate(-45deg);
  white-space: nowrap;
  margin-top: 1.5rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 1rem;
  margin-top: 1.5rem;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 1.5rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  border-left: 4px solid #3b82f6;
}

.stat-label {
  font-size: 0.875rem;
  color: #64748b;
  margin-bottom: 0.5rem;
}

.stat-value {
  font-size: 1.875rem;
  font-weight: 700;
  color: #0f172a;
}

.badge {
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.875rem;
  font-weight: 500;
}

.badge.success {
  background: #dcfce7;
  color: #166534;
}

.badge.warning {
  background: #fef3c7;
  color: #92400e;
}

.badge.danger {
  background: #fee2e2;
  color: #991b1b;
}

.positive-change {
  color: #16a34a;
  font-weight: 600;
}

.negative-change {
  color: #dc2626;
  font-weight: 600;
}

.empty-state {
  text-align: center;
  padding: 2rem;
  color: #64748b;
  font-size: 0.938rem;
}

.loading {
  text-align: center;
  padding: 3rem;
  color: #64748b;
}

.error {
  background: #fee2e2;
  color: #991b1b;
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
}
</style>
