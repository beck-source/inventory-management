<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">{{ mode === 'view' ? t('poModal.viewTitle') : t('poModal.createTitle') }}</h3>
            <button class="close-button" @click="close" :aria-label="t('poModal.close')">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <div class="item-summary">
              <div class="item-name">{{ translateProductName(backlogItem.item_name) }}</div>
              <div class="item-sku">{{ t('poModal.skuLine', { sku: backlogItem.item_sku, shortage }) }}</div>
            </div>

            <!-- View mode -->
            <template v-if="mode === 'view'">
              <div v-if="loading" class="state-message">{{ t('poModal.loading') }}</div>
              <div v-else-if="error" class="state-message error">{{ error }}</div>
              <div v-else-if="purchaseOrder" class="info-grid">
                <div class="info-item">
                  <div class="info-label">{{ t('poModal.supplier') }}</div>
                  <div class="info-value">{{ purchaseOrder.supplier_name }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('poModal.status') }}</div>
                  <div class="info-value">{{ statusLabel }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('poModal.quantity') }}</div>
                  <div class="info-value">{{ t('poModal.units', { count: purchaseOrder.quantity }) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('poModal.unitCost') }}</div>
                  <div class="info-value">{{ formatMoney(purchaseOrder.unit_cost) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('poModal.total') }}</div>
                  <div class="info-value">{{ formatMoney(viewTotal) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('poModal.expectedDelivery') }}</div>
                  <div class="info-value">{{ formatDate(purchaseOrder.expected_delivery_date) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('poModal.created') }}</div>
                  <div class="info-value">{{ formatDate(purchaseOrder.created_date) }}</div>
                </div>
                <div class="info-item full">
                  <div class="info-label">{{ t('poModal.notes') }}</div>
                  <div class="info-value">{{ purchaseOrder.notes || t('poModal.none') }}</div>
                </div>
              </div>
            </template>

            <!-- Create mode -->
            <form v-else id="po-form" class="po-form" @submit.prevent="submit">
              <div class="form-field">
                <label for="po-supplier">{{ t('poModal.supplier') }}</label>
                <input id="po-supplier" v-model.trim="form.supplier_name" type="text" required />
              </div>
              <div class="form-row">
                <div class="form-field">
                  <label for="po-quantity">{{ t('poModal.quantity') }}</label>
                  <input id="po-quantity" v-model.number="form.quantity" type="number" min="1" step="1" required />
                </div>
                <div class="form-field">
                  <label for="po-cost">{{ t('poModal.unitCostUsd') }}</label>
                  <input id="po-cost" v-model.number="form.unit_cost" type="number" min="0" step="0.01" required />
                </div>
              </div>
              <div class="form-field">
                <label for="po-date">{{ t('poModal.expectedDeliveryDate') }}</label>
                <input id="po-date" v-model="form.expected_delivery_date" type="date" :min="today" required />
                <div v-if="isPastDate" class="field-error">{{ t('poModal.pastDate') }}</div>
              </div>
              <div class="form-field">
                <label for="po-notes">{{ t('poModal.notesOptional') }}</label>
                <textarea id="po-notes" v-model="form.notes" rows="3"></textarea>
              </div>
              <div class="field-hint">{{ t('poModal.usdHint') }}</div>
              <div class="total-line">{{ t('poModal.total') }}: {{ formTotalLabel }}</div>
              <div v-if="error" class="state-message error">{{ error }}</div>
            </form>
          </div>

          <div class="modal-footer">
            <button class="btn-secondary" type="button" @click="close">
              {{ mode === 'view' ? t('poModal.close') : t('poModal.cancel') }}
            </button>
            <button
              v-if="mode !== 'view'"
              class="btn-primary"
              type="submit"
              form="po-form"
              :disabled="!isValid || submitting"
            >
              {{ submitting ? t('poModal.submitting') : t('poModal.submit') }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script>
import { ref, reactive, computed, watch } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

export default {
  name: 'PurchaseOrderModal',
  props: {
    isOpen: { type: Boolean, default: false },
    backlogItem: { type: Object, default: null },
    mode: { type: String, default: 'create', validator: (v) => ['create', 'view'].includes(v) }
  },
  emits: ['close', 'po-created'],
  setup(props, { emit }) {
    const { t, currentLocale, currentCurrency, translateProductName } = useI18n()
    const loading = ref(false)
    const submitting = ref(false)
    const error = ref(null)
    const purchaseOrder = ref(null)
    const form = reactive({
      supplier_name: '',
      quantity: 1,
      unit_cost: null,
      expected_delivery_date: '',
      notes: ''
    })

    const shortage = computed(() => {
      if (!props.backlogItem) return 0
      return Math.max(0, props.backlogItem.quantity_needed - props.backlogItem.quantity_available)
    })

    // Local calendar date as YYYY-MM-DD. toISOString() would give the UTC date, which is
    // "yesterday"/"tomorrow" near midnight for non-UTC users and wrongly accept/reject today.
    // YYYY-MM-DD strings compare correctly with plain string comparison.
    const today = computed(() => {
      const d = new Date()
      const pad = (n) => String(n).padStart(2, '0')
      return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
    })
    // The native `min` attribute is only a hint (typed or pasted values bypass it),
    // so the same rule is enforced here and on the server.
    const isPastDate = computed(() =>
      !!form.expected_delivery_date && form.expected_delivery_date < today.value
    )

    const isValid = computed(() =>
      form.supplier_name.length > 0 &&
      Number.isInteger(form.quantity) && form.quantity >= 1 &&
      typeof form.unit_cost === 'number' && form.unit_cost > 0 &&
      !!form.expected_delivery_date &&
      !isPastDate.value
    )

    const formTotal = computed(() => (form.quantity || 0) * (form.unit_cost || 0))
    const viewTotal = computed(() => {
      const po = purchaseOrder.value
      if (!po) return 0
      // Prefer the server-provided total; fall back to quantity * unit cost
      return po.total_cost ?? po.total ?? po.quantity * po.unit_cost
    })

    const resetForm = () => {
      form.supplier_name = ''
      form.quantity = Math.max(1, shortage.value)
      form.unit_cost = null
      form.expected_delivery_date = ''
      form.notes = ''
    }

    const loadPurchaseOrder = async () => {
      loading.value = true
      try {
        purchaseOrder.value = await api.getPurchaseOrderByBacklogItem(props.backlogItem.id)
      } catch (err) {
        console.error('Failed to load purchase order:', err)
        error.value = err.response?.status === 404
          ? t('poModal.notFound')
          : t('poModal.loadFailed')
      } finally {
        loading.value = false
      }
    }

    // Reset state each time the modal opens (or the item changes while open)
    watch(
      () => [props.isOpen, props.backlogItem, props.mode],
      () => {
        if (!props.isOpen || !props.backlogItem) return
        error.value = null
        purchaseOrder.value = null
        submitting.value = false
        if (props.mode === 'view') {
          loadPurchaseOrder()
        } else {
          resetForm()
        }
      },
      { immediate: true }
    )

    const submit = async () => {
      if (!isValid.value || submitting.value) return
      submitting.value = true
      error.value = null
      try {
        const po = await api.createPurchaseOrder({
          backlog_item_id: props.backlogItem.id,
          supplier_name: form.supplier_name,
          quantity: form.quantity,
          unit_cost: form.unit_cost,
          expected_delivery_date: form.expected_delivery_date,
          notes: form.notes || null
        })
        emit('po-created', po)
        emit('close')
      } catch (err) {
        console.error('Failed to create purchase order:', err)
        error.value = err.response?.data?.detail && typeof err.response.data.detail === 'string'
          ? err.response.data.detail
          : t('poModal.createFailed')
      } finally {
        submitting.value = false
      }
    }

    const close = () => emit('close')

    // Money display follows the active currency (JPY is a fixed-rate conversion of USD).
    // The API is USD-only, so the unit cost INPUT stays in USD (labelled "(USD)" with a hint)
    // and form.unit_cost is POSTed untouched. Converting on input would introduce rounding
    // (yen / 150 rarely gives clean cents). Everything shown is derived from the same USD value.
    const formatMoney = (value) => {
      const n = Number(value)
      if (!isFinite(n)) return t('common.noData')
      return formatCurrencyWithDecimals(n, currentCurrency.value, 2)
    }

    // In JPY mode, also show the USD amount so the total visibly matches the USD cost entered
    const formTotalLabel = computed(() => {
      const converted = formatMoney(formTotal.value)
      return currentCurrency.value === 'USD'
        ? converted
        : `${converted} (${formatCurrencyWithDecimals(formTotal.value, 'USD', 2)})`
    })

    // Known statuses (e.g. Pending) are translated; unknown values fall back to the raw text
    const statusLabel = computed(() => {
      const status = purchaseOrder.value?.status
      if (!status) return t('common.noData')
      const key = `poModal.statusValues.${String(status).toLowerCase()}`
      const label = t(key)
      return label === key ? status : label
    })

    const formatDate = (dateString) => {
      if (!dateString) return t('common.noData')
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return t('common.noData')
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return date.toLocaleDateString(locale, { year: 'numeric', month: 'long', day: 'numeric' })
    }

    return {
      loading, submitting, error, purchaseOrder, form,
      shortage, isValid, isPastDate, today, formTotal, viewTotal,
      submit, close, formatMoney, formatDate, formTotalLabel, statusLabel,
      t, translateProductName
    }
  }
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 1rem;
}

.modal-container {
  background: white;
  border-radius: 12px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.15);
  max-width: 600px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1.5rem;
  border-bottom: 1px solid #e2e8f0;
}

.modal-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
}

.close-button {
  background: none;
  border: none;
  color: #64748b;
  cursor: pointer;
  padding: 0.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  transition: all 0.15s ease;
}

.close-button:hover {
  background: #f1f5f9;
  color: #0f172a;
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 1.5rem 2rem;
}

.item-summary {
  padding-bottom: 1rem;
  margin-bottom: 1.5rem;
  border-bottom: 1px solid #e2e8f0;
}

.item-name {
  font-size: 1.125rem;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 0.25rem;
}

.item-sku {
  font-size: 0.875rem;
  color: #64748b;
  font-family: 'Monaco', 'Courier New', monospace;
}

.po-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
}

.form-field label {
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
}

.form-field input,
.form-field textarea {
  padding: 0.625rem 0.75rem;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  font-size: 0.938rem;
  font-family: inherit;
  color: #0f172a;
  background: white;
}

.form-field input:focus,
.form-field textarea:focus {
  outline: none;
  border-color: #64748b;
  box-shadow: 0 0 0 3px rgba(100, 116, 139, 0.15);
}

.total-line {
  font-size: 0.938rem;
  font-weight: 600;
  color: #0f172a;
  text-align: right;
}

.field-hint {
  color: #64748b;
  font-size: 0.8125rem;
}

.state-message {
  padding: 0.75rem 1rem;
  border-radius: 8px;
  background: #f1f5f9;
  color: #475569;
  font-size: 0.875rem;
}

.field-error {
  margin-top: 0.25rem;
  color: #991b1b;
  font-size: 0.8125rem;
}

.state-message.error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.5rem;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.info-item.full {
  grid-column: 1 / -1;
}

.info-label {
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
}

.info-value {
  font-size: 0.938rem;
  color: #0f172a;
  font-weight: 500;
}

.modal-footer {
  padding: 1.5rem;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}

.btn-secondary,
.btn-primary {
  padding: 0.625rem 1.25rem;
  border-radius: 8px;
  font-weight: 500;
  font-size: 0.875rem;
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary {
  background: #f1f5f9;
  border: 1px solid #e2e8f0;
  color: #334155;
}

.btn-secondary:hover {
  background: #e2e8f0;
  border-color: #cbd5e1;
}

.btn-primary {
  background: #0f172a;
  border: 1px solid #0f172a;
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background: #1e293b;
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform 0.2s ease;
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}
</style>
