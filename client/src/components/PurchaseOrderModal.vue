<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" role="dialog" aria-modal="true" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">
              {{ mode === 'view' ? t('purchaseOrder.viewTitle') : t('purchaseOrder.createTitle') }}
            </h3>
            <button class="close-button" :aria-label="t('common.close')" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <form class="modal-body" @submit.prevent="submit">
            <div class="item-summary">
              <div class="item-name">{{ translateProductName(backlogItem.item_name) }}</div>
              <div class="item-meta">
                {{ t('purchaseOrder.sku') }}: {{ backlogItem.item_sku }}
                <span class="sep">/</span>
                {{ t('purchaseOrder.order') }}: {{ backlogItem.order_id }}
              </div>
              <div class="item-meta">
                {{ t('purchaseOrder.shortage') }}: {{ shortage }}
              </div>
            </div>

            <div v-if="mode === 'view' && viewLoading" class="state-msg">{{ t('common.loading') }}</div>
            <div v-else-if="mode === 'view' && !po" class="state-msg">{{ t('purchaseOrder.notFound') }}</div>

            <!-- View mode: read-only data of the existing PO -->
            <div v-else-if="mode === 'view'" class="info-grid">
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.poId') }}</div>
                <div class="info-value mono">{{ po.id }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.status') }}</div>
                <div class="info-value">{{ po.status }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.supplier') }}</div>
                <div class="info-value">{{ po.supplier_name }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.quantity') }}</div>
                <div class="info-value">{{ po.quantity }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.unitCost') }}</div>
                <div class="info-value">{{ formatCurrencyWithDecimals(po.unit_cost, currentCurrency, 2) }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.expectedDelivery') }}</div>
                <div class="info-value">{{ formatDate(po.expected_delivery_date) }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.createdDate') }}</div>
                <div class="info-value">{{ formatDate(po.created_date) }}</div>
              </div>
              <div v-if="po.notes" class="info-item full">
                <div class="info-label">{{ t('purchaseOrder.notes') }}</div>
                <div class="info-value">{{ po.notes }}</div>
              </div>
            </div>

            <!-- Create mode -->
            <div v-else class="form-grid">
              <label class="field full">
                <span class="info-label">{{ t('purchaseOrder.supplier') }}</span>
                <input v-model.trim="form.supplier_name" type="text" required maxlength="100" />
              </label>
              <label class="field">
                <span class="info-label">{{ t('purchaseOrder.quantity') }}</span>
                <input v-model.number="form.quantity" type="number" min="1" step="1" required />
              </label>
              <label class="field">
                <span class="info-label">{{ t('purchaseOrder.unitCost') }}</span>
                <input v-model.number="form.unit_cost" type="number" min="0" step="0.01" required />
              </label>
              <label class="field full">
                <span class="info-label">{{ t('purchaseOrder.expectedDelivery') }}</span>
                <input v-model="form.expected_delivery_date" type="date" required />
              </label>
              <label class="field full">
                <span class="info-label">{{ t('purchaseOrder.notes') }}</span>
                <textarea v-model.trim="form.notes" rows="2" maxlength="500"></textarea>
              </label>
              <div class="total">
                {{ t('purchaseOrder.total') }}: {{ formatCurrency(totalCost) }}
              </div>
            </div>

            <div v-if="errorMsg" class="error-msg" role="alert">{{ errorMsg }}</div>

            <div class="modal-footer">
              <button type="button" class="btn-secondary" @click="close">{{ t('common.close') }}</button>
              <button v-if="mode === 'create'" type="submit" class="btn-primary" :disabled="submitting">
                {{ submitting ? t('common.loading') : t('purchaseOrder.confirm') }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed, reactive, ref, watch, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const { t, translateProductName, currentLocale, currentCurrency } = useI18n()

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  backlogItem: { type: Object, default: null },
  // 'create' | 'view'
  mode: { type: String, default: 'create' }
})

// po-created payload = PurchaseOrder returned by the API (id, backlog_item_id, ...)
const emit = defineEmits(['close', 'po-created'])

const form = reactive({
  supplier_name: '',
  quantity: 1,
  unit_cost: 0,
  expected_delivery_date: '',
  notes: ''
})
const submitting = ref(false)
const errorMsg = ref('')
const viewLoading = ref(false)
const fetchedPo = ref(null)

const shortage = computed(() => {
  if (!props.backlogItem) return 0
  return Math.max(0, props.backlogItem.quantity_needed - props.backlogItem.quantity_available)
})

// Existing PO: the one attached locally by Dashboard, else the one fetched from the API
const po = computed(() => props.backlogItem?.purchase_order || fetchedPo.value)

const totalCost = computed(() => (Number(form.quantity) || 0) * (Number(form.unit_cost) || 0))

const close = () => emit('close')

const onKeydown = (e) => {
  if (e.key === 'Escape') close()
}

// Reset state every time the modal opens; also manage the Escape listener
watch(
  () => [props.isOpen, props.backlogItem, props.mode],
  async ([open]) => {
    if (!open) {
      document.removeEventListener('keydown', onKeydown)
      return
    }
    document.addEventListener('keydown', onKeydown)
    errorMsg.value = ''
    submitting.value = false
    fetchedPo.value = null
    if (!props.backlogItem) return

    if (props.mode === 'create') {
      form.supplier_name = ''
      form.quantity = shortage.value || 1
      form.unit_cost = 0
      form.expected_delivery_date = props.backlogItem.expected_date
        ? String(props.backlogItem.expected_date).slice(0, 10)
        : ''
      form.notes = ''
    } else if (!props.backlogItem.purchase_order) {
      viewLoading.value = true
      try {
        fetchedPo.value = await api.getPurchaseOrderByBacklogItem(props.backlogItem.id)
      } catch (err) {
        console.error('Failed to load purchase order', err)
      } finally {
        viewLoading.value = false
      }
    }
  },
  { immediate: true }
)

onBeforeUnmount(() => document.removeEventListener('keydown', onKeydown))

const submit = async () => {
  if (submitting.value || props.mode !== 'create') return
  errorMsg.value = ''
  submitting.value = true
  try {
    const created = await api.createPurchaseOrder({
      backlog_item_id: props.backlogItem.id,
      supplier_name: form.supplier_name,
      quantity: form.quantity,
      unit_cost: form.unit_cost,
      expected_delivery_date: form.expected_delivery_date,
      notes: form.notes || null
    })
    emit('po-created', created)
  } catch (err) {
    console.error('Failed to create purchase order', err)
    errorMsg.value = err?.response?.data?.detail && typeof err.response.data.detail === 'string'
      ? err.response.data.detail
      : t('purchaseOrder.createError')
  } finally {
    submitting.value = false
  }
}

const formatDate = (dateString) => {
  if (!dateString) return 'N/A'
  // 'YYYY-MM-DD' strings are parsed as UTC by new Date(str), which shifts the
  // day back in timezones west of UTC. Build a local date from the parts instead.
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(dateString))
  const date = match
    ? new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]))
    : new Date(dateString)
  if (isNaN(date.getTime())) return dateString
  return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric'
  })
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(23, 35, 47, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: var(--space-4);
}

.modal-container {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-float);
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
  padding: var(--space-4) var(--space-5);
  border-bottom: 1px solid var(--line);
}

.modal-title {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--ink);
}

.close-button {
  background: none;
  border: none;
  color: var(--ink-muted);
  cursor: pointer;
  padding: var(--space-2);
  display: flex;
  border-radius: var(--radius-control);
}

.close-button:hover {
  background: var(--ground);
  color: var(--ink);
}

.modal-body {
  overflow-y: auto;
  padding: var(--space-5);
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.item-summary {
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--line);
}

.item-name {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--ink);
}

.item-meta {
  font-size: 0.875rem;
  color: var(--ink-muted);
  margin-top: var(--space-1);
}

.sep {
  margin: 0 var(--space-2);
}

.info-grid,
.form-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--space-4);
}

.full {
  grid-column: 1 / -1;
}

.info-item,
.field {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.info-label {
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--ink-muted);
}

.info-value {
  font-size: 0.938rem;
  color: var(--ink);
  font-weight: 500;
}

.mono {
  font-family: 'Monaco', 'Courier New', monospace;
}

.field input,
.field textarea {
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--line);
  border-radius: var(--radius-control);
  font: inherit;
  color: var(--ink);
  background: var(--surface);
}

.field input:focus,
.field textarea:focus {
  outline: 2px solid var(--signal);
  outline-offset: 0;
  border-color: var(--signal);
}

.total {
  grid-column: 1 / -1;
  font-weight: 600;
  color: var(--ink);
}

.state-msg {
  color: var(--ink-muted);
  font-size: 0.875rem;
}

.error-msg {
  padding: var(--space-3);
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: var(--radius-control);
  color: #991b1b;
  font-size: 0.875rem;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-3);
  padding-top: var(--space-4);
  border-top: 1px solid var(--line);
}

.btn-secondary,
.btn-primary {
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-control);
  font: inherit;
  font-weight: 500;
  font-size: 0.875rem;
  cursor: pointer;
}

.btn-secondary {
  background: var(--surface);
  border: 1px solid var(--line);
  color: var(--ink);
}

.btn-secondary:hover {
  background: var(--ground);
}

.btn-primary {
  background: var(--signal);
  border: 1px solid var(--signal-strong);
  color: var(--ink);
}

.btn-primary:hover:not(:disabled) {
  background: var(--signal-strong);
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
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
