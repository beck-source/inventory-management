<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div
          ref="dialogRef"
          class="modal-container"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="titleId"
          tabindex="-1"
          @click.stop
          @keydown="onDialogKeydown"
        >
          <div class="modal-header">
            <h3 :id="titleId" class="modal-title">
              {{ mode === 'view' ? t('purchaseOrder.viewTitle') : t('purchaseOrder.createTitle') }}
            </h3>
            <button type="button" class="close-button" :aria-label="t('common.close')" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <div class="item-summary">
              <div class="item-name">{{ translateProductName(backlogItem.item_name) }}</div>
              <div class="item-sku">SKU: {{ backlogItem.item_sku }}</div>
            </div>

            <!-- View mode -->
            <template v-if="mode === 'view'">
              <div v-if="viewLoading" class="state-message">{{ t('common.loading') }}</div>
              <div v-else-if="viewError" class="error-message" role="alert">{{ viewError }}</div>
              <dl v-else-if="purchaseOrder" class="po-details">
                <div class="po-row">
                  <dt>{{ t('purchaseOrder.poId') }}</dt>
                  <dd>{{ purchaseOrder.id }}</dd>
                </div>
                <div class="po-row">
                  <dt>{{ t('purchaseOrder.supplierName') }}</dt>
                  <dd>{{ purchaseOrder.supplier_name }}</dd>
                </div>
                <div class="po-row">
                  <dt>{{ t('purchaseOrder.quantity') }}</dt>
                  <dd>{{ purchaseOrder.quantity.toLocaleString() }}</dd>
                </div>
                <div class="po-row">
                  <dt>{{ t('purchaseOrder.unitCost') }}</dt>
                  <dd>{{ formatMoney(purchaseOrder.unit_cost) }}</dd>
                </div>
                <div class="po-row">
                  <dt>{{ t('purchaseOrder.totalCost') }}</dt>
                  <dd>
                    {{
                      formatMoney(purchaseOrder.quantity * purchaseOrder.unit_cost)
                    }}
                  </dd>
                </div>
                <div class="po-row">
                  <dt>{{ t('purchaseOrder.expectedDeliveryDate') }}</dt>
                  <dd>{{ purchaseOrder.expected_delivery_date }}</dd>
                </div>
                <div class="po-row">
                  <dt>{{ t('purchaseOrder.status') }}</dt>
                  <dd>{{ purchaseOrder.status }}</dd>
                </div>
                <div class="po-row">
                  <dt>{{ t('purchaseOrder.createdDate') }}</dt>
                  <dd>{{ purchaseOrder.created_date }}</dd>
                </div>
                <div v-if="purchaseOrder.notes" class="po-row">
                  <dt>{{ t('purchaseOrder.notes') }}</dt>
                  <dd class="po-notes">{{ purchaseOrder.notes }}</dd>
                </div>
              </dl>
            </template>

            <!-- Create mode -->
            <form v-else novalidate @submit.prevent="submit">
              <div v-if="submitError" class="error-message" role="alert">{{ submitError }}</div>

              <div class="form-group">
                <label :for="`${uid}-supplier`">{{ t('purchaseOrder.supplierName') }}</label>
                <input
                  :id="`${uid}-supplier`"
                  ref="firstFieldRef"
                  v-model="form.supplier_name"
                  type="text"
                  maxlength="100"
                  required
                  :aria-invalid="!!fieldErrors.supplier_name"
                  :aria-describedby="fieldErrors.supplier_name ? `${uid}-supplier-err` : undefined"
                />
                <div v-if="fieldErrors.supplier_name" :id="`${uid}-supplier-err`" class="field-error">
                  {{ fieldErrors.supplier_name }}
                </div>
              </div>

              <div class="form-row">
                <div class="form-group">
                  <label :for="`${uid}-qty`">{{ t('purchaseOrder.quantity') }}</label>
                  <input
                    :id="`${uid}-qty`"
                    v-model="form.quantity"
                    type="number"
                    min="1"
                    max="1000000"
                    step="1"
                    required
                    :aria-invalid="!!fieldErrors.quantity"
                    :aria-describedby="fieldErrors.quantity ? `${uid}-qty-err` : undefined"
                  />
                  <div v-if="fieldErrors.quantity" :id="`${uid}-qty-err`" class="field-error">
                    {{ fieldErrors.quantity }}
                  </div>
                </div>

                <div class="form-group">
                  <label :for="`${uid}-cost`">{{ t('purchaseOrder.unitCost') }}</label>
                  <input
                    :id="`${uid}-cost`"
                    v-model="form.unit_cost"
                    type="number"
                    min="0"
                    max="1000000"
                    step="0.01"
                    required
                    :aria-invalid="!!fieldErrors.unit_cost"
                    :aria-describedby="fieldErrors.unit_cost ? `${uid}-cost-err` : undefined"
                  />
                  <div v-if="fieldErrors.unit_cost" :id="`${uid}-cost-err`" class="field-error">
                    {{ fieldErrors.unit_cost }}
                  </div>
                </div>
              </div>

              <div class="form-group">
                <label :for="`${uid}-date`">{{ t('purchaseOrder.expectedDeliveryDate') }}</label>
                <input
                  :id="`${uid}-date`"
                  v-model="form.expected_delivery_date"
                  type="date"
                  required
                  :aria-invalid="!!fieldErrors.expected_delivery_date"
                  :aria-describedby="fieldErrors.expected_delivery_date ? `${uid}-date-err` : undefined"
                />
                <div v-if="fieldErrors.expected_delivery_date" :id="`${uid}-date-err`" class="field-error">
                  {{ fieldErrors.expected_delivery_date }}
                </div>
              </div>

              <div class="form-group">
                <label :for="`${uid}-notes`">{{ t('purchaseOrder.notes') }}</label>
                <textarea
                  :id="`${uid}-notes`"
                  v-model="form.notes"
                  rows="3"
                  maxlength="500"
                  :aria-invalid="!!fieldErrors.notes"
                  :aria-describedby="fieldErrors.notes ? `${uid}-notes-err` : undefined"
                ></textarea>
                <div v-if="fieldErrors.notes" :id="`${uid}-notes-err`" class="field-error">{{ fieldErrors.notes }}</div>
              </div>

              <div class="form-actions">
                <button type="button" class="btn-secondary" @click="close">{{ t('common.cancel') }}</button>
                <button type="submit" class="btn-primary" :disabled="submitting">
                  {{ submitting ? t('purchaseOrder.submitting') : t('purchaseOrder.submit') }}
                </button>
              </div>
            </form>
          </div>

          <div v-if="mode === 'view'" class="modal-footer">
            <button type="button" class="btn-secondary" @click="close">{{ t('common.close') }}</button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, reactive, watch, nextTick, onBeforeUnmount } from 'vue'
import axios from 'axios'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

const props = defineProps({
  isOpen: { type: Boolean, required: true },
  backlogItem: { type: Object, default: null },
  mode: { type: String, default: 'create' } // 'create' | 'view'
})
const emit = defineEmits(['close', 'po-created'])

const { t, formatMoney, translateProductName } = useI18n()

// Unique id per instance so label/aria ids never collide
const uid = `po-modal-${Math.random().toString(36).slice(2, 8)}`
const titleId = `${uid}-title`

const dialogRef = ref(null)
const firstFieldRef = ref(null)

const form = reactive({
  supplier_name: '',
  quantity: '',
  unit_cost: '',
  expected_delivery_date: '',
  notes: ''
})
const fieldErrors = reactive({})
const submitError = ref('')
const submitting = ref(false)

const purchaseOrder = ref(null)
const viewLoading = ref(false)
const viewError = ref('')

// Element that had focus before the modal opened; focus returns there on close
let previouslyFocused = null
// Request sequence id: only the latest view fetch may write state
let requestId = 0

const close = () => {
  // Block closing mid-submit so a late success cannot update a closed modal's parent unexpectedly
  if (submitting.value) return
  emit('close')
}

const resetForm = () => {
  const item = props.backlogItem
  // Prefill with the shortage so a single PO covers what is missing
  const shortage = item ? Math.max(item.quantity_needed - item.quantity_available, 1) : ''
  form.supplier_name = ''
  form.quantity = shortage
  form.unit_cost = ''
  form.expected_delivery_date = ''
  form.notes = ''
  Object.keys(fieldErrors).forEach((k) => delete fieldErrors[k])
  submitError.value = ''
}

const loadPurchaseOrder = async () => {
  const id = ++requestId
  viewLoading.value = true
  viewError.value = ''
  purchaseOrder.value = null
  try {
    const result = await api.getPurchaseOrderByBacklogItem(props.backlogItem.id)
    if (id !== requestId) return
    purchaseOrder.value = result
  } catch (err) {
    if (id !== requestId) return
    viewError.value =
      err.response?.status === 404 ? t('purchaseOrder.errors.loadNotFound') : t('purchaseOrder.errors.loadFailed')
    console.error('Purchase order load error:', err)
  } finally {
    if (id === requestId) viewLoading.value = false
  }
}

const isValidDate = (value) => {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false
  const d = new Date(`${value}T00:00:00Z`)
  return !isNaN(d.getTime()) && d.toISOString().slice(0, 10) === value
}

// Mirrors the backend constraints so most errors surface before the request
const validate = () => {
  Object.keys(fieldErrors).forEach((k) => delete fieldErrors[k])
  const supplier = String(form.supplier_name).trim()
  if (!supplier) fieldErrors.supplier_name = t('purchaseOrder.errors.supplierRequired')
  else if (supplier.length > 100) fieldErrors.supplier_name = t('purchaseOrder.errors.supplierTooLong')

  const qty = Number(form.quantity)
  if (form.quantity === '' || !Number.isInteger(qty) || qty < 1 || qty > 1000000) {
    fieldErrors.quantity = t('purchaseOrder.errors.quantityInvalid')
  }

  const cost = Number(form.unit_cost)
  if (form.unit_cost === '' || !Number.isFinite(cost) || cost <= 0 || cost > 1000000) {
    fieldErrors.unit_cost = t('purchaseOrder.errors.unitCostInvalid')
  }

  if (!isValidDate(form.expected_delivery_date)) {
    fieldErrors.expected_delivery_date = t('purchaseOrder.errors.dateRequired')
  }

  if (String(form.notes).length > 500) fieldErrors.notes = t('purchaseOrder.errors.notesTooLong')

  return Object.keys(fieldErrors).length === 0
}

const submit = async () => {
  if (submitting.value) return
  submitError.value = ''
  if (!validate()) return

  submitting.value = true
  try {
    const payload = {
      backlog_item_id: props.backlogItem.id,
      supplier_name: String(form.supplier_name).trim(),
      quantity: Number(form.quantity),
      unit_cost: Number(form.unit_cost),
      expected_delivery_date: form.expected_delivery_date
    }
    const notes = String(form.notes).trim()
    if (notes) payload.notes = notes

    const created = await api.createPurchaseOrder(payload)
    submitting.value = false
    emit('po-created', created)
  } catch (err) {
    submitting.value = false
    if (axios.isCancel(err)) return
    const status = err.response?.status
    if (status === 409) submitError.value = t('purchaseOrder.errors.conflict')
    else if (status === 404) submitError.value = t('purchaseOrder.errors.notFound')
    else submitError.value = t('purchaseOrder.errors.createFailed')
    console.error('Purchase order create error:', err)
  }
}

const focusableSelector =
  'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

// Keep Tab / Shift+Tab inside the dialog
const onDialogKeydown = (event) => {
  if (event.key !== 'Tab' || !dialogRef.value) return
  const nodes = dialogRef.value.querySelectorAll(focusableSelector)
  if (nodes.length === 0) return
  const first = nodes[0]
  const last = nodes[nodes.length - 1]
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first.focus()
  }
}

const onDocumentKeydown = (event) => {
  if (event.key === 'Escape') close()
}

watch(
  () => props.isOpen,
  async (open) => {
    if (open && props.backlogItem) {
      previouslyFocused = document.activeElement
      document.addEventListener('keydown', onDocumentKeydown)
      if (props.mode === 'view') loadPurchaseOrder()
      else resetForm()
      await nextTick()
      // Create mode: first field; view mode: the dialog itself (close button is reachable via Tab)
      ;(firstFieldRef.value || dialogRef.value)?.focus()
    } else {
      requestId++ // invalidate any in-flight view fetch
      document.removeEventListener('keydown', onDocumentKeydown)
      if (previouslyFocused && typeof previouslyFocused.focus === 'function') {
        previouslyFocused.focus()
      }
      previouslyFocused = null
    }
  }
)

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onDocumentKeydown)
})
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: var(--overlay);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 1rem;
}

.modal-container {
  background: var(--bg-surface);
  border-radius: 12px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.15);
  max-width: 600px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.modal-container:focus {
  outline: none;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1.5rem;
  border-bottom: 1px solid var(--border);
}

.modal-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.025em;
}

.close-button {
  background: none;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  padding: 0.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  transition: all 0.15s ease;
}

.close-button:hover {
  background: var(--bg-elevated);
  color: var(--text-primary);
}

.close-button:focus-visible,
.btn-primary:focus-visible,
.btn-secondary:focus-visible,
input:focus-visible,
textarea:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 2px;
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 1.5rem;
}

.item-summary {
  padding-bottom: 1rem;
  margin-bottom: 1.25rem;
  border-bottom: 1px solid var(--border);
}

.item-name {
  font-size: 1.125rem;
  font-weight: 600;
  color: var(--text-primary);
}

.item-sku {
  font-size: 0.875rem;
  color: var(--text-muted);
  margin-top: 0.25rem;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
  margin-bottom: 1rem;
  flex: 1;
}

.form-row {
  display: flex;
  gap: 1rem;
}

label {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text-primary);
}

input,
textarea {
  padding: 0.5rem 0.75rem;
  border: 1px solid var(--text-muted);
  border-radius: 6px;
  font-size: 0.875rem;
  font-family: inherit;
  color: var(--text-primary);
  background: var(--bg-input);
}

textarea {
  resize: vertical;
}

input[aria-invalid='true'],
textarea[aria-invalid='true'] {
  border-color: var(--danger-deep);
}

.field-error {
  font-size: 0.8125rem;
  color: var(--danger-deep);
}

.error-message {
  background: var(--danger-bg-soft);
  border: 1px solid var(--danger-border);
  color: var(--danger-fg);
  border-radius: 6px;
  padding: 0.75rem 1rem;
  margin-bottom: 1rem;
  font-size: 0.875rem;
}

.state-message {
  color: var(--text-muted);
  font-size: 0.875rem;
  padding: 1rem 0;
}

.form-actions,
.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}

.modal-footer {
  padding: 1rem 1.5rem;
  border-top: 1px solid var(--border);
}

.btn-primary,
.btn-secondary {
  padding: 0.5rem 1.25rem;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-primary {
  background: var(--bg-inverse);
  color: var(--text-inverse);
  border: 1px solid var(--text-primary);
}

.btn-primary:hover:not(:disabled) {
  background: var(--bg-inverse-hover);
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-secondary {
  background: var(--bg-surface);
  color: var(--text-primary);
  border: 1px solid var(--border-strong);
}

.btn-secondary:hover {
  background: var(--bg-elevated);
}

.po-details {
  margin: 0;
}

.po-row {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.625rem 0;
  border-bottom: 1px solid var(--border-subtle);
}

.po-row dt {
  font-size: 0.875rem;
  color: var(--text-muted);
}

.po-row dd {
  margin: 0;
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text-primary);
  text-align: right;
}

.po-notes {
  max-width: 60%;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}
</style>
