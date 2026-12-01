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
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budgetLabel') }}: {{ formatCurrency(budget) }}</h3>
        </div>
        <input
          type="range"
          class="budget-slider"
          v-model.number="budget"
          :min="0"
          :max="sliderMax"
          step="500"
        />
        <div class="budget-progress-bar">
          <div
            class="budget-progress"
            :class="{ danger: isOverBudget }"
            :style="{ width: budgetUsedPercent + '%' }"
          ></div>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.selected', { count: selectedItems.length }) }}</div>
          <div class="stat-value">{{ selectedItems.length }}</div>
        </div>
        <div class="stat-card" :class="isOverBudget ? 'danger' : 'success'">
          <div class="stat-label">{{ t('restocking.selectedCost') }}</div>
          <div class="stat-value">{{ formatCurrency(selectedTotal) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.candidates') }}</div>
          <div class="stat-value">{{ recommendations.length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.candidates') }} ({{ recommendations.length }})</h3>
        </div>
        <div v-if="recommendations.length === 0" class="loading">{{ t('restocking.noRecommendations') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.select') }}</th>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.itemName') }}</th>
                <th>{{ t('restocking.table.category') }}</th>
                <th>{{ t('restocking.table.warehouse') }}</th>
                <th>{{ t('restocking.table.currentDemand') }}</th>
                <th>{{ t('restocking.table.forecastedDemand') }}</th>
                <th>{{ t('restocking.table.demandGap') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.cost') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in recommendations" :key="item.sku" :class="{ 'row-selected': isSelected(item) }">
                <td>
                  <input
                    type="checkbox"
                    class="select-checkbox"
                    :checked="isSelected(item)"
                    @change="toggleItem(item)"
                  />
                </td>
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ item.name }}</td>
                <td>{{ item.category }}</td>
                <td>{{ item.warehouse }}</td>
                <td>{{ item.current_demand }}</td>
                <td>{{ item.forecasted_demand }}</td>
                <td><span class="badge increasing">+{{ item.demand_gap }}</span></td>
                <td>{{ formatCurrency(item.unit_cost) }}</td>
                <td>{{ item.recommended_quantity }}</td>
                <td><strong>{{ formatCurrency(item.recommended_cost) }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="order-actions">
          <button class="place-order-btn" :disabled="!canPlaceOrder" @click="placeOrder">
            {{ placingOrder ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
          <div v-if="selectedItems.length === 0" class="helper-text">
            {{ t('restocking.noItemsWarning') }}
          </div>
          <div v-else-if="isOverBudget" class="helper-text warning-text">
            {{ t('restocking.overBudgetWarning') }}
          </div>
          <div v-if="submitError" class="error">{{ submitError }}</div>
        </div>

        <div v-if="successMessage" class="success-banner">
          {{ t('restocking.orderSuccess', { orderNumber: lastOrderNumber }) }}
          <router-link to="/orders">{{ t('restocking.viewInOrders') }}</router-link>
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

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency } = useI18n()

    const currencySymbol = computed(() => {
      return currentCurrency.value === 'JPY' ? '¥' : '$'
    })

    const loading = ref(true)
    const error = ref(null)
    const recommendations = ref([])
    const budget = ref(10000)
    const manualOverrides = ref({})
    const placingOrder = ref(false)
    const submitError = ref(null)
    const successMessage = ref(null)
    const lastOrderNumber = ref(null)

    const { selectedLocation, selectedCategory } = useFilters()

    const formatCurrency = (value) => {
      return (value || 0).toLocaleString('en-US', {
        style: 'currency',
        currency: currentCurrency.value === 'JPY' ? 'JPY' : 'USD'
      })
    }

    const totalCandidatesCost = computed(() => {
      return recommendations.value.reduce((sum, item) => sum + item.recommended_cost, 0)
    })

    const sliderMax = computed(() => {
      return Math.max(5000, Math.ceil(totalCandidatesCost.value / 1000) * 1000)
    })

    const defaultSelectedSkus = computed(() => {
      const selected = new Set()
      let runningTotal = 0
      for (const item of recommendations.value) {
        if (runningTotal + item.recommended_cost <= budget.value) {
          selected.add(item.sku)
          runningTotal += item.recommended_cost
        }
      }
      return selected
    })

    const isSelected = (item) => {
      return manualOverrides.value[item.sku] ?? defaultSelectedSkus.value.has(item.sku)
    }

    const selectedItems = computed(() => {
      return recommendations.value.filter(item => isSelected(item))
    })

    const selectedTotal = computed(() => {
      return selectedItems.value.reduce((sum, item) => sum + item.recommended_cost, 0)
    })

    const budgetUsedPercent = computed(() => {
      if (!budget.value) return 0
      return Math.min(100, (selectedTotal.value / budget.value) * 100)
    })

    const isOverBudget = computed(() => selectedTotal.value > budget.value)

    const canPlaceOrder = computed(() => {
      return selectedItems.value.length > 0 && !isOverBudget.value && !placingOrder.value
    })

    const loadRecommendations = async () => {
      try {
        loading.value = true
        error.value = null
        recommendations.value = await api.getRestockingRecommendations({
          warehouse: selectedLocation.value,
          category: selectedCategory.value
        })
        manualOverrides.value = {}
        successMessage.value = null
      } catch (err) {
        error.value = 'Failed to load restocking recommendations: ' + err.message
      } finally {
        loading.value = false
      }
    }

    const toggleItem = (item) => {
      manualOverrides.value = {
        ...manualOverrides.value,
        [item.sku]: !isSelected(item)
      }
    }

    const placeOrder = async () => {
      if (!canPlaceOrder.value) return

      placingOrder.value = true
      submitError.value = null

      try {
        const result = await api.placeRestockingOrder({
          warehouse: selectedLocation.value,
          category: selectedCategory.value,
          items: selectedItems.value.map(i => ({ sku: i.sku, quantity: i.recommended_quantity }))
        })
        successMessage.value = true
        lastOrderNumber.value = result.order_number
        manualOverrides.value = {}
      } catch (err) {
        submitError.value = err.response?.data?.detail || ('Failed to place order: ' + err.message)
      } finally {
        placingOrder.value = false
      }
    }

    watch([selectedLocation, selectedCategory], () => {
      loadRecommendations()
    })

    onMounted(loadRecommendations)

    return {
      t,
      currencySymbol,
      loading,
      error,
      recommendations,
      budget,
      sliderMax,
      selectedItems,
      selectedTotal,
      budgetUsedPercent,
      isOverBudget,
      canPlaceOrder,
      placingOrder,
      submitError,
      successMessage,
      lastOrderNumber,
      isSelected,
      toggleItem,
      placeOrder,
      formatCurrency
    }
  }
}
</script>

<style scoped>
.budget-slider {
  width: 100%;
  accent-color: #2563eb;
  margin: 0.75rem 0;
}

.budget-progress-bar {
  width: 100%;
  height: 8px;
  background: #f1f5f9;
  border-radius: 4px;
  overflow: hidden;
}

.budget-progress {
  height: 100%;
  background: #2563eb;
  border-radius: 4px;
  transition: width 0.3s ease;
}

.budget-progress.danger {
  background: #dc2626;
}

.select-checkbox {
  accent-color: #2563eb;
  width: 16px;
  height: 16px;
  cursor: pointer;
}

.row-selected {
  background: #eff6ff;
}

.order-actions {
  margin-top: 1.25rem;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.5rem;
}

.place-order-btn {
  padding: 0.625rem 1.5rem;
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 0.938rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.helper-text {
  font-size: 0.875rem;
  color: #64748b;
}

.warning-text {
  color: #dc2626;
}

.success-banner {
  margin-top: 1.25rem;
  background: #d1fae5;
  border: 1px solid #a7f3d0;
  color: #065f46;
  padding: 1rem;
  border-radius: 8px;
  font-size: 0.938rem;
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.success-banner a {
  color: #065f46;
  font-weight: 600;
  text-decoration: underline;
}
</style>
