<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">
              {{ mode === 'view' ? t('purchaseOrder.viewTitle') : t('purchaseOrder.createTitle') }}
            </h3>
            <button class="close-button" type="button" :aria-label="t('purchaseOrder.close')" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <!-- Item summary (both modes) -->
            <div class="info-grid summary-grid">
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.itemName') }}</div>
                <div class="info-value">{{ translateProductName(backlogItem.item_name) }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.sku') }}</div>
                <div class="info-value sku">{{ backlogItem.item_sku }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.orderId') }}</div>
                <div class="info-value order-id">{{ backlogItem.order_id }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.shortage') }}</div>
                <div class="info-value shortage">{{ shortage }} {{ t('purchaseOrder.units') }}</div>
              </div>
            </div>

            <!-- Create mode -->
            <form
              v-if="mode === 'create'"
              id="po-form"
              class="po-form"
              novalidate
              @submit.prevent="submit"
            >
              <div class="form-field">
                <label for="po-supplier">{{ t('purchaseOrder.supplierName') }} *</label>
                <input
                  id="po-supplier"
                  v-model="form.supplierName"
                  type="text"
                  required
                  :placeholder="t('purchaseOrder.supplierPlaceholder')"
                />
              </div>

              <div class="form-row">
                <div class="form-field">
                  <label for="po-quantity">{{ t('purchaseOrder.quantity') }} *</label>
                  <input
                    id="po-quantity"
                    v-model.number="form.quantity"
                    type="number"
                    min="1"
                    step="1"
                    required
                  />
                </div>
                <div class="form-field">
                  <!-- The API stores USD, so the input is always dollars even when amounts display in yen -->
                  <label for="po-unit-cost">{{ t('purchaseOrder.unitCost') }} (USD) *</label>
                  <input
                    id="po-unit-cost"
                    v-model.number="form.unitCost"
                    type="number"
                    min="0"
                    step="0.01"
                    required
                  />
                </div>
              </div>

              <div class="form-field">
                <label for="po-delivery">{{ t('purchaseOrder.expectedDeliveryDate') }} *</label>
                <input
                  id="po-delivery"
                  v-model="form.expectedDeliveryDate"
                  type="date"
                  :min="today"
                  required
                />
              </div>

              <div class="form-field">
                <label for="po-notes">{{ t('purchaseOrder.notes') }}</label>
                <textarea
                  id="po-notes"
                  v-model="form.notes"
                  rows="3"
                  :placeholder="t('purchaseOrder.notesPlaceholder')"
                ></textarea>
              </div>

              <div class="total-row">
                <span class="info-label">{{ t('purchaseOrder.total') }}</span>
                <span class="total-value">{{ formatMoney(formTotal, currentCurrency) }}</span>
              </div>

              <div v-if="submitError" class="error-message" role="alert">{{ submitError }}</div>
            </form>

            <!-- View mode -->
            <div v-else class="po-details">
              <div v-if="viewLoading" class="state-message">{{ t('purchaseOrder.loading') }}</div>
              <div v-else-if="viewError" class="error-message" role="alert">{{ viewError }}</div>
              <div v-else-if="purchaseOrder" class="info-grid">
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.poId') }}</div>
                  <div class="info-value order-id">{{ purchaseOrder.id }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.supplierName') }}</div>
                  <div class="info-value">{{ purchaseOrder.supplier_name }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.quantity') }}</div>
                  <div class="info-value">{{ purchaseOrder.quantity }} {{ t('purchaseOrder.units') }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.unitCost') }}</div>
                  <div class="info-value">{{ formatMoney(purchaseOrder.unit_cost, currentCurrency) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.total') }}</div>
                  <div class="info-value">{{ formatMoney(viewTotal, currentCurrency) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.expectedDeliveryDate') }}</div>
                  <div class="info-value">{{ formatDate(purchaseOrder.expected_delivery_date) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.status') }}</div>
                  <div class="info-value">
                    <span class="badge" :class="statusClass">{{ statusLabel }}</span>
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.createdDate') }}</div>
                  <div class="info-value">{{ formatDate(purchaseOrder.created_date) }}</div>
                </div>
                <div v-if="purchaseOrder.notes" class="info-item full-row">
                  <div class="info-label">{{ t('purchaseOrder.notes') }}</div>
                  <div class="info-value notes">{{ purchaseOrder.notes }}</div>
                </div>
              </div>
            </div>
          </div>

          <div class="modal-footer">
            <template v-if="mode === 'create'">
              <button class="btn-secondary" type="button" @click="close">
                {{ t('purchaseOrder.cancel') }}
              </button>
              <button class="btn-primary" type="submit" form="po-form" :disabled="!isValid || submitting">
                {{ submitting ? t('purchaseOrder.submitting') : t('purchaseOrder.submit') }}
              </button>
            </template>
            <button v-else class="btn-secondary" type="button" @click="close">
              {{ t('purchaseOrder.close') }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

// Unit costs carry cents (e.g. $12.50), so USD amounts show 2 decimals; JPY is always whole yen
const formatMoney = (amount, currency) => formatCurrencyWithDecimals(amount, currency, 2)
import { api } from '../api'

const { t, translateProductName, currentCurrency, currentLocale } = useI18n()

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false
  },
  backlogItem: {
    type: Object,
    default: null
  },
  mode: {
    type: String,
    default: 'create',
    validator: (value) => ['create', 'view'].includes(value)
  },
  unitCost: {
    type: Number,
    default: null
  }
})

const emit = defineEmits(['close', 'po-created', 'po-exists'])

// Math.abs matches the dashboard row's shortage display
const shortage = computed(() => {
  if (!props.backlogItem) return 0
  return Math.abs(props.backlogItem.quantity_needed - props.backlogItem.quantity_available)
})

// Today as YYYY-MM-DD in local time (toISOString would use UTC and can be off by a day)
const getLocalToday = () => {
  const d = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}
const today = ref(getLocalToday())

// ---- Create mode ----
const form = reactive({
  supplierName: '',
  quantity: 1,
  unitCost: '',
  expectedDeliveryDate: '',
  notes: ''
})
const submitting = ref(false)
const submitError = ref('')

const resetForm = () => {
  today.value = getLocalToday() // refresh in case the page stayed open past midnight
  form.supplierName = ''
  form.quantity = shortage.value > 0 ? shortage.value : 1
  form.unitCost = props.unitCost != null ? props.unitCost : ''
  form.expectedDeliveryDate = ''
  form.notes = ''
  submitting.value = false
  submitError.value = ''
}

// v-model.number yields '' for an empty field, so check types explicitly
const isValid = computed(() => {
  const qty = form.quantity
  const cost = form.unitCost
  return (
    form.supplierName.trim().length > 0 &&
    typeof qty === 'number' && Number.isInteger(qty) && qty > 0 &&
    typeof cost === 'number' && Number.isFinite(cost) && cost >= 0 &&
    form.expectedDeliveryDate !== '' &&
    form.expectedDeliveryDate >= today.value // ISO date strings compare lexicographically
  )
})

const formTotal = computed(() => {
  const qty = typeof form.quantity === 'number' ? form.quantity : 0
  const cost = typeof form.unitCost === 'number' ? form.unitCost : 0
  return qty * cost
})

const submit = async () => {
  if (!isValid.value || submitting.value || !props.backlogItem) return
  const itemId = props.backlogItem.id
  const notes = form.notes.trim()

  submitting.value = true
  submitError.value = ''
  try {
    const response = await api.createPurchaseOrder({
      backlog_item_id: itemId,
      supplier_name: form.supplierName.trim(),
      quantity: form.quantity,
      unit_cost: form.unitCost,
      expected_delivery_date: form.expectedDeliveryDate,
      notes: notes || null
    })
    // api wrapper already unwraps response.data
    emit('po-created', response)
  } catch (err) {
    const status = err?.response?.status
    if (status === 409) {
      // The dashboard's has_purchase_order was stale (PO made elsewhere); let the
      // parent mark the row and switch to view mode instead of retrying forever
      emit('po-exists', itemId)
    } else if (status === 422) submitError.value = t('purchaseOrder.errors.invalidInput')
    else submitError.value = t('purchaseOrder.errors.generic')
    console.error('Failed to create purchase order', err)
  } finally {
    submitting.value = false
  }
}

// ---- View mode ----
const purchaseOrder = ref(null)
const viewLoading = ref(false)
const viewError = ref('')
// Incremented on every load/close so late responses from older requests are ignored
let requestToken = 0

const loadPurchaseOrder = async () => {
  const token = ++requestToken
  const itemId = props.backlogItem?.id
  purchaseOrder.value = null
  viewError.value = ''
  if (!itemId) return

  viewLoading.value = true
  try {
    const response = await api.getPurchaseOrderByBacklogItem(itemId)
    if (token !== requestToken) return // modal closed or item changed meanwhile
    purchaseOrder.value = response
  } catch (err) {
    if (token !== requestToken) return
    viewError.value = err?.response?.status === 404
      ? t('purchaseOrder.errors.notFound')
      : t('purchaseOrder.errors.loadFailed')
    console.error('Failed to load purchase order', err)
  } finally {
    if (token === requestToken) viewLoading.value = false
  }
}

const viewTotal = computed(() => {
  if (!purchaseOrder.value) return 0
  return purchaseOrder.value.quantity * purchaseOrder.value.unit_cost
})

const statusClass = computed(() => {
  const status = (purchaseOrder.value?.status || '').toLowerCase()
  if (status === 'pending') return 'warning'
  if (status === 'approved' || status === 'ordered' || status === 'shipped') return 'info'
  if (status === 'received' || status === 'delivered' || status === 'completed') return 'success'
  if (status === 'cancelled' || status === 'rejected') return 'danger'
  return 'info'
})

const statusLabel = computed(() => {
  const status = purchaseOrder.value?.status
  if (!status) return '-'
  return status === 'Pending' ? t('purchaseOrder.statusPending') : status
})

// Parse "YYYY-MM-DD" as a local date (new Date(str) would treat it as UTC and may show the previous day)
const parseDate = (value) => {
  if (!value) return null
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value)
  const date = match
    ? new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]))
    : new Date(value)
  return isNaN(date.getTime()) ? null : date
}

const formatDate = (value) => {
  const date = parseDate(value)
  if (!date) return '-'
  const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
  return date.toLocaleDateString(locale, { year: 'numeric', month: 'long', day: 'numeric' })
}

// ---- Lifecycle: (re)initialise whenever the modal opens or the item/mode changes ----
watch(
  () => [props.isOpen, props.backlogItem, props.mode],
  () => {
    if (!props.isOpen || !props.backlogItem) {
      requestToken++ // invalidate any in-flight GET
      viewLoading.value = false
      return
    }
    if (props.mode === 'view') {
      loadPurchaseOrder()
    } else {
      requestToken++
      resetForm()
    }
  },
  { immediate: true }
)

const close = () => {
  emit('close')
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
  max-width: 700px;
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
  padding: 2rem;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1.5rem;
}

.summary-grid {
  padding-bottom: 1.5rem;
  border-bottom: 1px solid #e2e8f0;
  margin-bottom: 1.5rem;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.info-item.full-row {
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

.info-value.order-id,
.info-value.sku {
  font-family: 'Monaco', 'Courier New', monospace;
  color: #2563eb;
}

.info-value.shortage {
  color: #dc2626;
  font-weight: 700;
}

.info-value.notes {
  white-space: pre-wrap;
  font-weight: 400;
}

.po-form {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.form-row {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1rem;
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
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
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.form-field textarea {
  resize: vertical;
}

.form-field input:focus,
.form-field textarea:focus {
  outline: none;
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.15);
}

.total-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1rem 1.25rem;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
}

.total-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.state-message {
  color: #64748b;
  font-size: 0.938rem;
  text-align: center;
  padding: 1.5rem 0;
}

.error-message {
  padding: 0.75rem 1rem;
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 8px;
  color: #991b1b;
  font-size: 0.875rem;
}

.badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  border-radius: 6px;
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success {
  background: #dcfce7;
  color: #166534;
}

.badge.info {
  background: #dbeafe;
  color: #1e40af;
}

.badge.warning {
  background: #fef3c7;
  color: #92400e;
}

.badge.danger {
  background: #fecaca;
  color: #991b1b;
}

.modal-footer {
  padding: 1.5rem;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}

.btn-secondary {
  padding: 0.625rem 1.25rem;
  background: #f1f5f9;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  font-weight: 500;
  font-size: 0.875rem;
  color: #334155;
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary:hover {
  background: #e2e8f0;
  border-color: #cbd5e1;
}

.btn-primary {
  padding: 0.625rem 1.25rem;
  background: #0f172a;
  border: 1px solid #0f172a;
  border-radius: 8px;
  font-weight: 500;
  font-size: 0.875rem;
  color: white;
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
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
