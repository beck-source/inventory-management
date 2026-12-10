<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div
          class="modal-container"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="titleId"
          @click.stop
        >
          <div class="modal-header">
            <h3 :id="titleId" class="modal-title">
              {{ mode === 'view' ? t('purchaseOrders.viewTitle') : t('purchaseOrders.createTitle') }}
            </h3>
            <button class="close-button" type="button" :aria-label="t('purchaseOrders.close')" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <!-- CREATE MODE -->
          <form v-if="mode === 'create'" class="po-form" novalidate @submit.prevent="submit">
            <div class="modal-body">
              <div class="info-grid">
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrders.orderId') }}</div>
                  <div class="info-value mono">{{ backlogItem.order_id }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrders.sku') }}</div>
                  <div class="info-value mono">{{ backlogItem.item_sku }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrders.product') }}</div>
                  <div class="info-value">{{ translateProductName(backlogItem.item_name) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrders.shortage') }}</div>
                  <div class="info-value danger">{{ shortage }} {{ t('purchaseOrders.units') }}</div>
                </div>
              </div>

              <div class="form-grid">
                <div class="form-field full">
                  <label :for="ids.supplier">{{ t('purchaseOrders.supplierName') }}</label>
                  <input
                    :id="ids.supplier"
                    v-model="form.supplier_name"
                    type="text"
                    maxlength="200"
                    autocomplete="off"
                  />
                  <span v-if="errors.supplier_name" class="field-error">{{ errors.supplier_name }}</span>
                </div>

                <div class="form-field">
                  <label :for="ids.quantity">{{ t('purchaseOrders.quantity') }}</label>
                  <input :id="ids.quantity" v-model="form.quantity" type="number" min="1" step="1" />
                  <span v-if="errors.quantity" class="field-error">{{ errors.quantity }}</span>
                </div>

                <div class="form-field">
                  <label :for="ids.unitCost">{{ t('purchaseOrders.unitCostUsd') }}</label>
                  <input :id="ids.unitCost" v-model="form.unit_cost" type="number" min="0" step="0.01" />
                  <span v-if="errors.unit_cost" class="field-error">{{ errors.unit_cost }}</span>
                </div>

                <div class="form-field">
                  <label :for="ids.date">{{ t('purchaseOrders.expectedDelivery') }}</label>
                  <input :id="ids.date" v-model="form.expected_delivery_date" type="date" :min="today" />
                  <span v-if="errors.expected_delivery_date" class="field-error">{{ errors.expected_delivery_date }}</span>
                </div>

                <div class="form-field total-field">
                  <span class="field-label">{{ t('purchaseOrders.total') }}</span>
                  <span class="total-value">{{ formatMoney(total) }}</span>
                  <span v-if="currentCurrency === 'JPY'" class="hint">{{ t('purchaseOrders.convertedHint') }}</span>
                </div>

                <div class="form-field full">
                  <label :for="ids.notes">{{ t('purchaseOrders.notes') }}</label>
                  <textarea :id="ids.notes" v-model="form.notes" rows="3" maxlength="1000"></textarea>
                  <span v-if="errors.notes" class="field-error">{{ errors.notes }}</span>
                </div>
              </div>

              <div v-if="submitError" class="alert-error" role="alert">{{ submitError }}</div>
            </div>

            <div class="modal-footer">
              <button type="button" class="btn-secondary" @click="close">{{ t('purchaseOrders.cancel') }}</button>
              <button type="submit" class="btn-primary" :disabled="!isValid || submitting">
                {{ submitting ? t('purchaseOrders.submitting') : t('purchaseOrders.submit') }}
              </button>
            </div>
          </form>

          <!-- VIEW MODE -->
          <div v-else class="view-wrapper">
            <div class="modal-body">
              <div v-if="loadingPO" class="state-message">{{ t('common.loading') }}</div>
              <div v-else-if="loadError" class="alert-error" role="alert">{{ loadError }}</div>
              <div v-else-if="po" class="info-grid">
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrders.poNumber') }}</div>
                  <div class="info-value mono">{{ po.id }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrders.status') }}</div>
                  <div class="info-value">
                    <span class="badge" :class="statusClass">{{ statusLabel }}</span>
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrders.supplierName') }}</div>
                  <div class="info-value">{{ po.supplier_name }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrders.product') }}</div>
                  <div class="info-value">{{ translateProductName(backlogItem.item_name) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrders.quantity') }}</div>
                  <div class="info-value">{{ po.quantity }} {{ t('purchaseOrders.units') }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrders.unitCost') }}</div>
                  <div class="info-value">{{ formatMoney(po.unit_cost, 2) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrders.total') }}</div>
                  <div class="info-value strong">{{ formatMoney(po.quantity * po.unit_cost) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrders.expectedDelivery') }}</div>
                  <div class="info-value">{{ formatDate(po.expected_delivery_date) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrders.createdDate') }}</div>
                  <div class="info-value">{{ formatDate(po.created_date) }}</div>
                </div>
                <div v-if="po.notes" class="info-item full">
                  <div class="info-label">{{ t('purchaseOrders.notes') }}</div>
                  <div class="info-value notes">{{ po.notes }}</div>
                </div>
              </div>
            </div>
            <div class="modal-footer">
              <button type="button" class="btn-secondary" @click="close">{{ t('purchaseOrders.close') }}</button>
            </div>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script>
import { ref, reactive, computed, watch, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

// Unique id prefix so label/input bindings stay unique if the modal is ever mounted twice
let uid = 0

// Local-time YYYY-MM-DD (toISOString would use UTC and can be off by a day)
const toIsoDate = (d) => {
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

const addDays = (days) => {
  const d = new Date()
  d.setDate(d.getDate() + days)
  return toIsoDate(d)
}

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

    const base = `po-${++uid}`
    const titleId = `${base}-title`
    const ids = {
      supplier: `${base}-supplier`,
      quantity: `${base}-quantity`,
      unitCost: `${base}-unit-cost`,
      date: `${base}-date`,
      notes: `${base}-notes`
    }

    const today = ref(toIsoDate(new Date()))
    const form = reactive({
      supplier_name: '',
      quantity: '',
      unit_cost: '',
      expected_delivery_date: '',
      notes: ''
    })
    const submitting = ref(false)
    const submitError = ref(null)

    const po = ref(null)
    const loadingPO = ref(false)
    const loadError = ref(null)

    const shortage = computed(() => {
      if (!props.backlogItem) return 0
      return Math.max(props.backlogItem.quantity_needed - props.backlogItem.quantity_available, 0)
    })

    // Validation mirrors the backend rules so the user gets feedback before a round trip
    const errors = computed(() => {
      const e = {}
      const supplier = form.supplier_name.trim()
      if (!supplier) e.supplier_name = t('purchaseOrders.errors.supplierRequired')
      else if (supplier.length > 200) e.supplier_name = t('purchaseOrders.errors.supplierTooLong')

      // v-model on number inputs yields '' when empty; Number('') is 0 so check explicitly
      const qty = form.quantity === '' || form.quantity === null ? NaN : Number(form.quantity)
      if (!Number.isInteger(qty) || qty <= 0) e.quantity = t('purchaseOrders.errors.quantityInvalid')

      const cost = form.unit_cost === '' || form.unit_cost === null ? NaN : Number(form.unit_cost)
      if (!Number.isFinite(cost) || cost < 0) e.unit_cost = t('purchaseOrders.errors.unitCostInvalid')

      if (!form.expected_delivery_date) e.expected_delivery_date = t('purchaseOrders.errors.dateRequired')
      // ISO date strings compare correctly as plain strings
      else if (form.expected_delivery_date < today.value) e.expected_delivery_date = t('purchaseOrders.errors.datePast')

      if (form.notes.length > 1000) e.notes = t('purchaseOrders.errors.notesTooLong')
      return e
    })

    const isValid = computed(() => Object.keys(errors.value).length === 0)

    const total = computed(() => {
      const qty = Number(form.quantity)
      const cost = Number(form.unit_cost)
      if (!Number.isFinite(qty) || !Number.isFinite(cost)) return 0
      return qty * cost
    })

    // Amounts are stored in USD; formatCurrency converts when the UI currency is JPY
    const formatMoney = (amount, decimals = 0) => {
      if (currentCurrency.value === 'JPY') return formatCurrency(amount, 'JPY')
      return formatCurrencyWithDecimals(amount, 'USD', decimals)
    }

    const formatDate = (dateString) => {
      if (!dateString) return '-'
      // Date-only ISO strings parse as UTC midnight, which shifts the day west of UTC; parse as local time instead
      const date = /^\d{4}-\d{2}-\d{2}$/.test(dateString) ? new Date(`${dateString}T00:00:00`) : new Date(dateString)
      if (isNaN(date.getTime())) return '-'
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return date.toLocaleDateString(locale, { month: 'short', day: 'numeric', year: 'numeric' })
    }

    const statusClass = computed(() => {
      const map = { pending: 'warning', ordered: 'info', received: 'success', cancelled: 'danger' }
      return map[po.value?.status] || 'info'
    })
    const statusLabel = computed(() => {
      const status = po.value?.status
      const key = `purchaseOrders.statuses.${status}`
      const label = t(key)
      // t() returns the key when missing; fall back to the raw status
      return label === key ? status : label
    })

    const resetForm = () => {
      today.value = toIsoDate(new Date())
      form.supplier_name = ''
      form.quantity = shortage.value > 0 ? shortage.value : ''
      form.unit_cost = ''
      form.expected_delivery_date = addDays(14)
      form.notes = ''
      submitError.value = null
      submitting.value = false
    }

    const loadPO = async () => {
      if (!props.backlogItem) return
      loadingPO.value = true
      loadError.value = null
      po.value = null
      const requestedId = props.backlogItem.id
      try {
        const data = await api.getPurchaseOrderByBacklogItem(requestedId)
        // Ignore stale responses if the modal was closed/reopened for another item meanwhile
        if (props.backlogItem?.id !== requestedId || !props.isOpen) return
        po.value = data
      } catch (err) {
        if (props.backlogItem?.id !== requestedId || !props.isOpen) return
        loadError.value = extractError(err, t('purchaseOrders.errors.loadFailed'))
      } finally {
        if (props.backlogItem?.id === requestedId) loadingPO.value = false
      }
    }

    // Backend `detail` is a string for 400/404/409 and an array of {loc, msg} for 422
    const extractError = (err, fallback) => {
      const detail = err?.response?.data?.detail
      if (typeof detail === 'string' && detail) return detail
      if (Array.isArray(detail) && detail.length) {
        return detail
          .map((d) => {
            const field = Array.isArray(d.loc) ? d.loc.filter((p) => p !== 'body').join('.') : ''
            return field ? `${field}: ${d.msg}` : d.msg
          })
          .join('; ')
      }
      return fallback
    }

    const submit = async () => {
      if (!isValid.value || submitting.value || !props.backlogItem) return
      submitting.value = true
      submitError.value = null
      try {
        const payload = {
          backlog_item_id: props.backlogItem.id,
          supplier_name: form.supplier_name.trim(),
          quantity: Number(form.quantity),
          unit_cost: Number(form.unit_cost),
          expected_delivery_date: form.expected_delivery_date
        }
        const notes = form.notes.trim()
        if (notes) payload.notes = notes
        const created = await api.createPurchaseOrder(payload)
        emit('po-created', created)
      } catch (err) {
        // Keep the form filled so the user can correct and retry
        submitError.value = extractError(err, t('purchaseOrders.errors.createFailed'))
      } finally {
        submitting.value = false
      }
    }

    const close = () => emit('close')

    const onKeydown = (e) => {
      if (e.key === 'Escape' && props.isOpen) close()
    }

    // Reset/load every time the modal opens (or is reopened for another item or mode)
    watch(
      () => [props.isOpen, props.backlogItem?.id, props.mode],
      ([open]) => {
        if (!open || !props.backlogItem) return
        if (props.mode === 'view') loadPO()
        else resetForm()
      },
      { immediate: true }
    )

    // Only listen for Escape while open
    watch(
      () => props.isOpen,
      (open) => {
        if (open) document.addEventListener('keydown', onKeydown)
        else document.removeEventListener('keydown', onKeydown)
      },
      { immediate: true }
    )
    onBeforeUnmount(() => document.removeEventListener('keydown', onKeydown))

    return {
      t, currentCurrency, translateProductName,
      titleId, ids, today, form, errors, isValid, total, shortage,
      submitting, submitError, po, loadingPO, loadError,
      statusClass, statusLabel, formatMoney, formatDate, submit, close
    }
  }
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: var(--space-4);
}

.modal-container {
  background: white;
  border-radius: var(--radius-lg);
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.15);
  max-width: 640px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.po-form,
.view-wrapper {
  display: flex;
  flex-direction: column;
  min-height: 0;
  flex: 1;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-6);
  border-bottom: 1px solid var(--color-border);
}

.modal-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.close-button {
  background: none;
  border: none;
  color: var(--color-text-muted);
  cursor: pointer;
  padding: var(--space-2);
  display: flex;
  border-radius: var(--radius-sm);
  transition: all 0.15s ease;
}

.close-button:hover {
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-6);
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--space-5);
  margin-bottom: var(--space-6);
}

.view-wrapper .info-grid {
  margin-bottom: 0;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  min-width: 0;
}

.info-item.full,
.form-field.full {
  grid-column: 1 / -1;
}

.info-label,
.form-field label,
.field-label {
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--color-text-muted);
}

.info-value {
  font-size: 0.938rem;
  color: var(--color-text);
  font-weight: 500;
  overflow-wrap: anywhere;
}

.info-value.mono {
  font-family: 'Monaco', 'Courier New', monospace;
  color: var(--color-accent);
}

.info-value.danger { color: var(--color-danger); font-weight: 700; }
.info-value.strong { font-weight: 700; }
.info-value.notes { white-space: pre-wrap; }

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--space-4);
  padding-top: var(--space-5);
  border-top: 1px solid var(--color-border);
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.form-field input,
.form-field textarea {
  padding: 0.625rem var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: 0.875rem;
  font-family: inherit;
  color: var(--color-text);
  background: white;
}

.form-field textarea { resize: vertical; }

.form-field input:focus,
.form-field textarea:focus {
  outline: 2px solid var(--color-accent);
  outline-offset: 0;
}

.field-error {
  font-size: 0.75rem;
  color: var(--color-danger);
}

.total-field { justify-content: flex-end; }

.total-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--color-text);
}

.hint {
  font-size: 0.75rem;
  color: var(--color-text-muted);
}

.alert-error {
  margin-top: var(--space-4);
  padding: var(--space-3) var(--space-4);
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: var(--radius-md);
  color: #991b1b;
  font-size: 0.875rem;
}

.state-message {
  text-align: center;
  color: var(--color-text-muted);
  padding: var(--space-6);
}

.badge {
  display: inline-block;
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-sm);
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.warning { background: #fef3c7; color: #92400e; }
.badge.info { background: #dbeafe; color: #1e40af; }
.badge.success { background: #dcfce7; color: #166534; }
.badge.danger { background: #fecaca; color: #991b1b; }

.modal-footer {
  padding: var(--space-6);
  border-top: 1px solid var(--color-border);
  display: flex;
  justify-content: flex-end;
  gap: var(--space-3);
}

.btn-secondary,
.btn-primary {
  padding: 0.625rem var(--space-5);
  border-radius: var(--radius-md);
  font-weight: 500;
  font-size: 0.875rem;
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary {
  background: var(--color-surface-muted);
  border: 1px solid var(--color-border);
  color: var(--color-text-body);
}

.btn-secondary:hover {
  background: var(--color-border);
  border-color: var(--color-border-strong);
}

.btn-primary {
  background: var(--color-accent);
  border: 1px solid var(--color-accent);
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background: var(--color-accent-strong);
  border-color: var(--color-accent-strong);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

@media (max-width: 520px) {
  .info-grid,
  .form-grid { grid-template-columns: 1fr; }
}

.modal-enter-active,
.modal-leave-active { transition: opacity 0.2s ease; }
.modal-enter-from,
.modal-leave-to { opacity: 0; }
.modal-enter-active .modal-container,
.modal-leave-active .modal-container { transition: transform 0.2s ease; }
.modal-enter-from .modal-container,
.modal-leave-to .modal-container { transform: scale(0.95); }
</style>
