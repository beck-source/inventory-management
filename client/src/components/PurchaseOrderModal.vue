<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">{{ mode === 'view' ? 'Purchase Order' : 'Create Purchase Order' }}</h3>
            <button class="close-button" @click="close" aria-label="Close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <div class="item-heading">
              <div class="item-name">{{ translateProductName(backlogItem.item_name) }}</div>
              <div class="item-meta">SKU: {{ backlogItem.item_sku }} &middot; Shortage: {{ shortage }} units</div>
            </div>

            <div v-if="loading" class="status-text">Loading...</div>
            <div v-else-if="error" class="error-text">{{ error }}</div>

            <!-- View mode: read-only details of the existing PO -->
            <dl v-else-if="mode === 'view' && purchaseOrder" class="po-details">
              <dt>PO number</dt><dd>{{ purchaseOrder.id }}</dd>
              <dt>Status</dt><dd>{{ purchaseOrder.status }}</dd>
              <dt>Supplier</dt><dd>{{ purchaseOrder.supplier_name }}</dd>
              <dt>Quantity</dt><dd>{{ purchaseOrder.quantity.toLocaleString() }}</dd>
              <dt>Unit cost</dt><dd>{{ formatMoney(purchaseOrder.unit_cost) }}</dd>
              <dt>Total</dt><dd>{{ formatMoney(purchaseOrder.quantity * purchaseOrder.unit_cost) }}</dd>
              <dt>Created</dt><dd>{{ purchaseOrder.created_date }}</dd>
              <dt>Expected delivery</dt><dd>{{ purchaseOrder.expected_delivery_date }}</dd>
              <template v-if="purchaseOrder.notes"><dt>Notes</dt><dd>{{ purchaseOrder.notes }}</dd></template>
            </dl>

            <!-- Create mode -->
            <form v-else-if="mode === 'create'" class="po-form" @submit.prevent="submit">
              <label>
                Supplier
                <input v-model="form.supplier_name" type="text" required />
              </label>
              <div class="form-row">
                <label>
                  Quantity
                  <input v-model.number="form.quantity" type="number" min="1" required />
                </label>
                <label>
                  Unit cost (USD)
                  <input v-model.number="form.unit_cost" type="number" min="0.01" step="0.01" required />
                </label>
              </div>
              <label>
                Expected delivery date
                <input v-model="form.expected_delivery_date" type="date" required />
              </label>
              <label>
                Notes (optional)
                <textarea v-model="form.notes" rows="2"></textarea>
              </label>
              <div class="total-line">Total: <strong>{{ formatMoney(total) }}</strong></div>
              <button type="submit" class="btn-primary" :disabled="submitting">
                {{ submitting ? 'Creating...' : 'Create Purchase Order' }}
              </button>
            </form>
          </div>

          <div class="modal-footer">
            <button class="btn-secondary" @click="close">Close</button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

const { translateProductName } = useI18n()

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  backlogItem: { type: Object, default: null },
  mode: { type: String, default: 'create' } // 'create' or 'view'
})

const emit = defineEmits(['close', 'po-created'])

const loading = ref(false)
const submitting = ref(false)
const error = ref(null)
const purchaseOrder = ref(null)
const form = ref({})

const shortage = computed(() => {
  if (!props.backlogItem) return 0
  return Math.abs(props.backlogItem.quantity_needed - props.backlogItem.quantity_available)
})

const total = computed(() => (Number(form.value.quantity) || 0) * (Number(form.value.unit_cost) || 0))

const formatMoney = (amount) => `$${Number(amount).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

const close = () => emit('close')

// Reset or load state each time the modal opens, so a previous item's data never shows
watch(() => [props.isOpen, props.backlogItem, props.mode], async () => {
  if (!props.isOpen || !props.backlogItem) return
  error.value = null
  purchaseOrder.value = null

  if (props.mode === 'view') {
    loading.value = true
    try {
      purchaseOrder.value = await api.getPurchaseOrderByBacklogItem(props.backlogItem.id)
    } catch (err) {
      error.value = 'Failed to load purchase order: ' + (err.response?.data?.detail || err.message)
    } finally {
      loading.value = false
    }
  } else {
    // Default the quantity to the shortage so the common case needs no typing
    form.value = {
      supplier_name: '',
      quantity: shortage.value,
      unit_cost: null,
      expected_delivery_date: '',
      notes: ''
    }
  }
}, { immediate: true })

const submit = async () => {
  submitting.value = true
  error.value = null
  try {
    const po = await api.createPurchaseOrder({
      backlog_item_id: props.backlogItem.id,
      supplier_name: form.value.supplier_name.trim(),
      quantity: form.value.quantity,
      unit_cost: form.value.unit_cost,
      expected_delivery_date: form.value.expected_delivery_date,
      notes: form.value.notes?.trim() || null
    })
    emit('po-created', po)
  } catch (err) {
    error.value = 'Failed to create purchase order: ' + (err.response?.data?.detail || err.message)
  } finally {
    submitting.value = false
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
  max-width: 560px;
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
  border-radius: 6px;
}

.close-button:hover {
  background: #f1f5f9;
  color: #0f172a;
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 1.5rem;
}

.item-heading {
  margin-bottom: 1.25rem;
}

.item-name {
  font-weight: 600;
  font-size: 1.063rem;
  color: #0f172a;
}

.item-meta,
.status-text {
  font-size: 0.875rem;
  color: #64748b;
}

.error-text {
  color: #991b1b;
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 6px;
  padding: 0.625rem 0.875rem;
  font-size: 0.875rem;
  margin-bottom: 1rem;
}

.po-details {
  display: grid;
  grid-template-columns: 150px 1fr;
  row-gap: 0.625rem;
  font-size: 0.938rem;
}

.po-details dt {
  color: #64748b;
}

.po-details dd {
  color: #0f172a;
  font-weight: 500;
}

.po-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.po-form label {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
  font-size: 0.875rem;
  font-weight: 500;
  color: #334155;
}

.po-form input,
.po-form textarea {
  padding: 0.5rem 0.75rem;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font: inherit;
  color: #0f172a;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.total-line {
  font-size: 0.938rem;
  color: #64748b;
}

.total-line strong {
  color: #0f172a;
}

.btn-primary {
  padding: 0.625rem 1.25rem;
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
  font-family: inherit;
}

.btn-primary:hover:not(:disabled) {
  background: #1e293b;
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.modal-footer {
  padding: 1rem 1.5rem;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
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
  font-family: inherit;
}

.btn-secondary:hover {
  background: #e2e8f0;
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
