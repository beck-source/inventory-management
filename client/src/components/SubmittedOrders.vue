<template>
  <div class="card submitted-orders">
    <div class="card-header">
      <h3 class="card-title">{{ t('orders.submittedOrders.title') }} ({{ orders.length }})</h3>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else-if="orders.length === 0" class="empty-state">
      {{ t('orders.submittedOrders.empty') }}
    </div>
    <div v-else class="table-container">
      <table>
        <thead>
          <tr>
            <th>{{ t('orders.submittedOrders.orderId') }}</th>
            <th>{{ t('orders.submittedOrders.submitted') }}</th>
            <th>{{ t('orders.submittedOrders.items') }}</th>
            <th class="num">{{ t('orders.submittedOrders.total') }}</th>
            <th>{{ t('orders.submittedOrders.leadTime') }}</th>
            <th>{{ t('orders.submittedOrders.expectedDelivery') }}</th>
            <th>{{ t('orders.submittedOrders.status') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="order in orders" :key="order.id">
            <td><strong>{{ order.id }}</strong></td>
            <td>{{ formatDate(order.created_at) }}</td>
            <td>
              <span class="items-count" :title="itemsTitle(order)">
                {{ t('orders.itemsCount', { count: (order.items || []).length }) }}
              </span>
            </td>
            <td class="num"><strong>{{ formatCurrencyWithDecimals(order.total_cost, currentCurrency, 2) }}</strong></td>
            <td>{{ t('orders.submittedOrders.days', { count: order.lead_time_days }) }}</td>
            <td>{{ formatDate(order.expected_delivery_date) }}</td>
            <td><span class="badge info">{{ statusLabel(order.status) }}</span></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

export default {
  name: 'SubmittedOrders',
  setup() {
    const { t, currentCurrency, currentLocale } = useI18n()
    const loading = ref(true)
    const error = ref(null)
    const orders = ref([])

    const formatDate = (value) => {
      if (!value) return ''
      // Date-only strings (YYYY-MM-DD) are parsed as local dates to avoid timezone shifts
      const dateOnly = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value)
      const date = dateOnly
        ? new Date(Number(dateOnly[1]), Number(dateOnly[2]) - 1, Number(dateOnly[3]))
        : new Date(value)
      if (isNaN(date.getTime())) return String(value)
      return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    const itemsTitle = (order) =>
      (order.items || []).map(item => `${item.sku} x ${item.recommended_quantity}`).join('\n')

    // Fall back to the raw status when no locale key exists for it
    const statusLabel = (status) => {
      const key = `orders.submittedOrders.statuses.${status}`
      const label = t(key)
      return label === key ? status : label
    }

    onMounted(async () => {
      try {
        orders.value = await api.getSubmittedOrders()
      } catch (err) {
        error.value = t('orders.submittedOrders.loadError')
        console.error(err)
      } finally {
        loading.value = false
      }
    })

    return { t, currentCurrency, loading, error, orders, formatDate, itemsTitle, formatCurrencyWithDecimals, statusLabel }
  }
}
</script>

<style scoped>
.submitted-orders {
  margin-top: 1.5rem;
}

.empty-state {
  color: #64748b;
  font-size: 0.875rem;
  padding: 1rem 0;
}

.items-count {
  color: #0f172a;
  font-weight: 500;
  cursor: help;
  border-bottom: 1px dotted #64748b;
}

th.num,
td.num {
  text-align: right;
}
</style>
