<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card budget-card">
      <div class="budget-row">
        <label for="restock-budget" class="stat-label">{{ t('restocking.budgetLabel') }}</label>
        <strong class="budget-value">{{ formatMoney(budget) }}</strong>
      </div>
      <input
        id="restock-budget"
        v-model.number="budget"
        type="range"
        min="0"
        max="100000"
        step="500"
      />
    </div>

    <div v-if="loading && !recommendation" class="loading">{{ t('common.loading') }}</div>
    <div v-else>
      <div v-if="error" class="error">{{ error }}</div>
      <div v-if="successMessage" class="success-message">{{ successMessage }}</div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatMoney(budget) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.plannedSpend') }}</div>
          <div class="stat-value">{{ formatMoney(totalCost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatMoney(remaining) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header header-row">
          <h3 class="card-title">{{ t('restocking.recommendations', { count: items.length }) }}</h3>
          <button
            type="button"
            class="btn-primary"
            :disabled="items.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>
        <div v-if="items.length === 0" class="loading">{{ t('restocking.noItems') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.shortfall') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.supplier') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.item_name) }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td class="num">{{ item.shortfall.toLocaleString() }}</td>
                <td class="num">{{ item.quantity.toLocaleString() }}</td>
                <td class="num">{{ formatMoney(item.unit_cost) }}</td>
                <td class="num"><strong>{{ formatMoney(item.line_total) }}</strong></td>
                <td>{{ item.supplier_name }}</td>
                <td class="num">{{ item.lead_time_days }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

const budget = ref(25000)
const recommendation = ref(null)
const loading = ref(true)
const submitting = ref(false)
const error = ref(null)
const successMessage = ref(null)

const items = computed(() => recommendation.value?.items ?? [])
const totalCost = computed(() => recommendation.value?.total_cost ?? 0)
const remaining = computed(() => recommendation.value?.remaining ?? budget.value)

const formatMoney = (value) => {
  const symbol = currentCurrency.value === 'JPY' ? '¥' : '$'
  const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
  return `${symbol}${Number(value).toLocaleString(locale)}`
}

// Monotonic counter: only the latest request may write results, so a slow
// response for an old slider position cannot overwrite a newer one.
let requestSeq = 0

const loadRecommendations = async () => {
  const seq = ++requestSeq
  error.value = null
  loading.value = true
  try {
    const data = await api.getRestockRecommendations(budget.value)
    if (seq !== requestSeq) return
    recommendation.value = data
  } catch (err) {
    if (seq !== requestSeq) return
    error.value = err.response?.data?.detail || t('restocking.loadFailed')
  } finally {
    if (seq === requestSeq) loading.value = false
  }
}

// Debounce slider changes (300ms) to avoid a request per step
let debounceTimer = null
watch(budget, () => {
  successMessage.value = null
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(loadRecommendations, 300)
})

const placeOrder = async () => {
  if (items.value.length === 0 || submitting.value) return
  error.value = null
  successMessage.value = null
  submitting.value = true
  try {
    // Submit the budget/items the user is looking at, not a pending slider value
    const order = await api.createRestockOrder({
      budget: recommendation.value.budget,
      items: items.value.map(i => ({ sku: i.sku, quantity: i.quantity }))
    })
    successMessage.value = t('restocking.orderPlaced', {
      orderNumber: order.order_number,
      days: order.lead_time_days
    })
    await loadRecommendations()
  } catch (err) {
    const detail = err.response?.data?.detail
    error.value = typeof detail === 'string' ? detail : t('restocking.orderFailed')
  } finally {
    submitting.value = false
  }
}

onMounted(loadRecommendations)
onBeforeUnmount(() => clearTimeout(debounceTimer))
</script>

<style scoped>
.budget-card {
  padding: 1.25rem 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.budget-value {
  font-size: 1.25rem;
  color: #0f172a;
}

.header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

th.num,
td.num {
  text-align: right;
}
</style>
