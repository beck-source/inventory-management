<template>
  <div class="card">
    <div class="card-header">
      <h3 class="card-title">{{ t('submittedOrders.title') }}</h3>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else-if="!orders.length" class="loading">{{ t('submittedOrders.empty') }}</div>
    <div v-else class="table-container">
      <table>
        <thead>
          <tr>
            <th>{{ t('orders.table.orderNumber') }}</th>
            <th>{{ t('orders.table.status') }}</th>
            <th>{{ t('orders.table.items') }}</th>
            <th>{{ t('orders.table.totalValue') }}</th>
            <th>{{ t('orders.table.orderDate') }}</th>
            <th>{{ t('submittedOrders.leadTime') }}</th>
            <th>{{ t('orders.table.expectedDelivery') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="order in orders" :key="order.id">
            <td><strong>{{ order.order_number }}</strong></td>
            <td>
              <span class="badge info">{{ t(`status.${order.status.toLowerCase()}`) }}</span>
            </td>
            <td>
              <ul class="item-list">
                <li v-for="item in order.items" :key="item.item_sku">
                  {{ item.item_sku }} {{ translateProductName(item.item_name) }}
                  <span class="quantity">{{ t('orders.quantity') }}: {{ item.quantity }}</span>
                </li>
              </ul>
            </td>
            <td><strong>{{ formatCurrencyWithDecimals(order.total_cost, currentCurrency, 2) }}</strong></td>
            <td>{{ formatDate(order.order_date) }}</td>
            <td>{{ t('restocking.days', { count: order.lead_time_days }) }}</td>
            <td>{{ formatDate(order.expected_delivery) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const { t, currentLocale, currentCurrency, translateProductName } = useI18n()

const orders = ref([])
const loading = ref(true)
const error = ref(null)

const formatDate = (dateString) => {
  const date = new Date(dateString)
  if (isNaN(date.getTime())) return '-'
  return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric'
  })
}

// Restocking orders are not affected by the global filters, so one fetch on mount is enough
onMounted(async () => {
  try {
    orders.value = await api.getRestockOrders()
  } catch (err) {
    console.error(err)
    error.value = t('submittedOrders.loadError')
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.item-list {
  list-style: none;
}

.quantity {
  margin-left: 0.5rem;
  color: #64748b;
  white-space: nowrap;
}
</style>
