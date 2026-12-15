<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">{{ isView ? 'Purchase Order' : 'Create Purchase Order' }}</h3>
            <button class="close-button" aria-label="Close" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <div class="item-summary">
              <div class="item-name">{{ translateProductName(backlogItem.item_name) }}</div>
              <div class="item-meta">SKU {{ backlogItem.item_sku }} · Order {{ backlogItem.order_id }} · {{ shortage }} units short</div>
            </div>

            <div v-if="loading" class="state-message">Loading purchase order…</div>

            <template v-else-if="isView">
              <div v-if="loadError" class="error-message">{{ loadError }}</div>
              <div v-else-if="existingPO" class="info-grid">
                <div class="info-item"><div class="info-label">PO Number</div><div class="info-value">{{ existingPO.id }}</div></div>
                <div class="info-item"><div class="info-label">Status</div><div class="info-value">{{ existingPO.status }}</div></div>
                <div class="info-item"><div class="info-label">Supplier</div><div class="info-value">{{ existingPO.supplier_name }}</div></div>
                <div class="info-item"><div class="info-label">Quantity</div><div class="info-value">{{ existingPO.quantity }} units</div></div>
                <div class="info-item"><div class="info-label">Unit Cost</div><div class="info-value">{{ formatMoney(existingPO.unit_cost) }}</div></div>
                <div class="info-item"><div class="info-label">Total</div><div class="info-value">{{ formatMoney(existingPO.quantity * existingPO.unit_cost) }}</div></div>
                <div class="info-item"><div class="info-label">Created</div><div class="info-value">{{ existingPO.created_date }}</div></div>
                <div class="info-item"><div class="info-label">Expected Delivery</div><div class="info-value">{{ existingPO.expected_delivery_date }}</div></div>
                <div v-if="existingPO.notes" class="info-item full"><div class="info-label">Notes</div><div class="info-value">{{ existingPO.notes }}</div></div>
              </div>
            </template>

            <form v-else id="po-form" class="po-form" @submit.prevent="submit">
              <div class="form-group">
                <label for="po-supplier">Supplier</label>
                <input id="po-supplier" v-model="form.supplier_name" type="text" required />
              </div>
              <div class="form-row">
                <div class="form-group">
                  <label for="po-quantity">Quantity</label>
                  <input id="po-quantity" v-model.number="form.quantity" type="number" min="1" step="1" required />
                </div>
                <div class="form-group">
                  <label for="po-cost">Unit Cost ($)</label>
                  <input id="po-cost" v-model.number="form.unit_cost" type="number" min="0" step="0.01" required />
                </div>
              </div>
              <div class="form-group">
                <label for="po-date">Expected Delivery</label>
                <input id="po-date" v-model="form.expected_delivery_date" type="date" :min="today" required />
              </div>
              <div class="form-group">
                <label for="po-notes">Notes (optional)</label>
                <textarea id="po-notes" v-model="form.notes" rows="2"></textarea>
              </div>
              <div class="total-line">Total: <strong>{{ formatMoney((form.quantity || 0) * (form.unit_cost || 0)) }}</strong></div>
              <div v-if="submitError" class="error-message">{{ submitError }}</div>
            </form>
          </div>

          <div class="modal-footer">
            <button type="button" class="btn-secondary" @click="close">{{ isView ? 'Close' : 'Cancel' }}</button>
            <button v-if="!isView" type="submit" form="po-form" class="btn-primary" :disabled="submitting">
              {{ submitting ? 'Creating…' : 'Create PO' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

const { translateProductName } = useI18n()

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  backlogItem: { type: Object, default: null },
  mode: { type: String, default: 'create' } // 'create' | 'view'
})
const emit = defineEmits(['close', 'po-created'])

const isView = computed(() => props.mode === 'view')
const shortage = computed(() =>
  props.backlogItem ? Math.max(props.backlogItem.quantity_needed - props.backlogItem.quantity_available, 0) : 0
)
const today = new Date().toISOString().slice(0, 10)

const form = reactive({ supplier_name: '', quantity: 1, unit_cost: 0, expected_delivery_date: '', notes: '' })
const submitting = ref(false)
const submitError = ref('')
const loading = ref(false)
const loadError = ref('')
const existingPO = ref(null)

const formatMoney = (n) => `$${Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
const errorText = (err, fallback) => err?.response?.data?.detail || fallback

// Reset (create) or fetch (view) every time the modal opens, so a previous item's data never leaks in.
watch(
  () => [props.isOpen, props.backlogItem?.id, props.mode],
  async ([open]) => {
    if (!open || !props.backlogItem) return
    submitError.value = ''
    loadError.value = ''
    existingPO.value = null
    if (isView.value) {
      loading.value = true
      const itemId = props.backlogItem.id
      try {
        const po = await api.getPurchaseOrderByBacklogItem(itemId)
        // Ignore a stale response if the user switched items meanwhile
        if (props.backlogItem?.id === itemId) existingPO.value = po
      } catch (err) {
        loadError.value = errorText(err, 'Failed to load purchase order')
      } finally {
        loading.value = false
      }
    } else {
      Object.assign(form, { supplier_name: '', quantity: shortage.value || 1, unit_cost: 0, expected_delivery_date: '', notes: '' })
    }
  },
  { immediate: true }
)

const submit = async () => {
  if (submitting.value) return
  submitting.value = true
  submitError.value = ''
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
  } catch (err) {
    submitError.value = errorText(err, 'Failed to create purchase order')
  } finally {
    submitting.value = false
  }
}

const close = () => emit('close')
</script>

<style scoped>
.modal-overlay { position: fixed; inset: 0; background: rgba(0,0,0,.5); display: flex; align-items: center; justify-content: center; z-index: 2000; padding: 1rem; }
.modal-container { background: #fff; border-radius: 12px; box-shadow: 0 20px 50px rgba(0,0,0,.15); max-width: 560px; width: 100%; max-height: 90vh; overflow: hidden; display: flex; flex-direction: column; }
.modal-header { display: flex; justify-content: space-between; align-items: center; padding: 1.25rem 1.5rem; border-bottom: 1px solid #e5e7eb; }
.modal-title { margin: 0; font-size: 1.15rem; font-weight: 600; color: #111827; }
.close-button { background: none; border: none; cursor: pointer; color: #6b7280; padding: .25rem; border-radius: 6px; }
.close-button:hover { background: #f3f4f6; color: #111827; }
.modal-body { padding: 1.5rem; overflow-y: auto; }
.item-summary { margin-bottom: 1.25rem; }
.item-name { font-weight: 600; color: #111827; }
.item-meta { font-size: .85rem; color: #6b7280; margin-top: .25rem; }
.po-form { display: flex; flex-direction: column; gap: 1rem; }
.form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.form-group { display: flex; flex-direction: column; gap: .35rem; }
.form-group label { font-size: .8rem; font-weight: 500; color: #374151; }
.form-group input, .form-group textarea { padding: .5rem .65rem; border: 1px solid #d1d5db; border-radius: 6px; font: inherit; }
.form-group input:focus, .form-group textarea:focus { outline: 2px solid #3b82f6; outline-offset: -1px; }
.total-line { text-align: right; color: #374151; }
.info-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.info-item.full { grid-column: 1 / -1; }
.info-label { font-size: .75rem; text-transform: uppercase; letter-spacing: .04em; color: #6b7280; }
.info-value { font-weight: 500; color: #111827; margin-top: .15rem; }
.state-message { color: #6b7280; }
.error-message { background: #fef2f2; color: #b91c1c; border-radius: 6px; padding: .6rem .8rem; font-size: .875rem; }
.modal-footer { display: flex; justify-content: flex-end; gap: .75rem; padding: 1rem 1.5rem; border-top: 1px solid #e5e7eb; background: #f9fafb; }
.btn-secondary, .btn-primary { padding: .5rem 1.1rem; border-radius: 6px; font-weight: 500; cursor: pointer; }
.btn-secondary { background: #fff; border: 1px solid #d1d5db; color: #374151; }
.btn-secondary:hover { background: #f3f4f6; }
.btn-primary { background: #2563eb; border: 1px solid #2563eb; color: #fff; }
.btn-primary:hover:not(:disabled) { background: #1d4ed8; }
.btn-primary:disabled { opacity: .6; cursor: not-allowed; }
.modal-enter-active, .modal-leave-active { transition: opacity .2s ease; }
.modal-enter-from, .modal-leave-to { opacity: 0; }
</style>
