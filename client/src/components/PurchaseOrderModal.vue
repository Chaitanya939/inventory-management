<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen" class="modal-overlay" @click="close">
        <div class="modal-container" role="dialog" aria-modal="true" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">
              {{ mode === 'view' ? t('purchaseOrder.viewTitle') : t('purchaseOrder.createTitle') }}
            </h3>
            <button class="close-button" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <!-- Item summary (create mode) -->
            <div v-if="mode === 'create' && backlogItem" class="info-grid summary">
              <div class="info-item">
                <span class="info-label">{{ t('purchaseOrder.sku') }}</span>
                <span class="info-value mono">{{ backlogItem.item_sku }}</span>
              </div>
              <div class="info-item">
                <span class="info-label">{{ t('purchaseOrder.itemName') }}</span>
                <span class="info-value">{{ backlogItem.item_name }}</span>
              </div>
              <div class="info-item">
                <span class="info-label">{{ t('purchaseOrder.orderId') }}</span>
                <span class="info-value mono">{{ backlogItem.order_id }}</span>
              </div>
              <div class="info-item">
                <span class="info-label">{{ t('purchaseOrder.shortage') }}</span>
                <span class="info-value shortage">{{ shortage }}</span>
              </div>
            </div>

            <!-- Create form -->
            <form v-if="mode === 'create'" class="po-form" @submit.prevent="submit">
              <div class="form-group">
                <label for="po-supplier">{{ t('purchaseOrder.supplier') }}</label>
                <input id="po-supplier" v-model="form.supplier_name" type="text" class="po-input" required
                       :placeholder="t('purchaseOrder.supplierPlaceholder')" />
              </div>
              <div class="form-row">
                <div class="form-group">
                  <label for="po-qty">{{ t('purchaseOrder.quantity') }}</label>
                  <input id="po-qty" v-model.number="form.quantity" type="number" min="1" step="1" class="po-input" required />
                </div>
                <div class="form-group">
                  <label for="po-cost">{{ t('purchaseOrder.unitCost') }}</label>
                  <input id="po-cost" v-model.number="form.unit_cost" type="number" min="0" step="0.01" class="po-input" required />
                </div>
              </div>
              <div class="form-group">
                <label for="po-date">{{ t('purchaseOrder.expectedDelivery') }}</label>
                <input id="po-date" v-model="form.expected_delivery_date" type="date" :min="today" class="po-input" required />
              </div>
              <div class="form-group">
                <label for="po-notes">{{ t('purchaseOrder.notes') }}</label>
                <textarea id="po-notes" v-model="form.notes" rows="3" class="po-input"
                          :placeholder="t('purchaseOrder.notesPlaceholder')"></textarea>
              </div>

              <div class="total-row">
                <span class="info-label">{{ t('purchaseOrder.totalCost') }}</span>
                <span class="total-value">{{ money(formTotal) }}</span>
              </div>

              <div v-if="submitError" class="po-error" role="alert">{{ submitError }}</div>
              <!-- Hidden submit so Enter in a field submits the form -->
              <button type="submit" class="visually-hidden" tabindex="-1" aria-hidden="true"></button>
            </form>

            <!-- View mode -->
            <template v-else>
              <div v-if="loading" class="po-state">{{ t('common.loading') }}</div>
              <div v-else-if="loadError" class="po-error" role="alert">{{ loadError }}</div>
              <div v-else-if="po" class="info-grid">
                <div class="info-item">
                  <span class="info-label">{{ t('purchaseOrder.poNumber') }}</span>
                  <span class="info-value mono">{{ po.id }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">{{ t('purchaseOrder.status') }}</span>
                  <span><span class="status-badge">{{ po.status }}</span></span>
                </div>
                <div class="info-item">
                  <span class="info-label">{{ t('purchaseOrder.supplier') }}</span>
                  <span class="info-value">{{ po.supplier_name }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">{{ t('purchaseOrder.quantity') }}</span>
                  <span class="info-value">{{ po.quantity }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">{{ t('purchaseOrder.unitCost') }}</span>
                  <span class="info-value">{{ money(po.unit_cost) }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">{{ t('purchaseOrder.totalCost') }}</span>
                  <span class="info-value">{{ money(po.quantity * po.unit_cost) }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">{{ t('purchaseOrder.expectedDelivery') }}</span>
                  <span class="info-value">{{ po.expected_delivery_date }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">{{ t('purchaseOrder.createdDate') }}</span>
                  <span class="info-value">{{ po.created_date }}</span>
                </div>
                <div class="info-item full">
                  <span class="info-label">{{ t('purchaseOrder.notes') }}</span>
                  <span class="info-value notes">{{ po.notes || t('purchaseOrder.noNotes') }}</span>
                </div>
              </div>
            </template>
          </div>

          <div class="modal-footer">
            <button class="btn-secondary" type="button" @click="close">
              {{ mode === 'view' ? t('profileDetails.close') : t('common.cancel') }}
            </button>
            <button v-if="mode === 'create'" class="btn-primary" type="button" :disabled="!canSubmit" @click="submit">
              {{ submitting ? t('purchaseOrder.submitting') : t('purchaseOrder.submit') }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useI18n } from '../composables/useI18n'
import { api } from '../api'

// Local YYYY-MM-DD (toISOString would shift the date for non-UTC timezones)
const toDateString = (d) => {
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

export default {
  name: 'PurchaseOrderModal',
  props: {
    isOpen: { type: Boolean, required: true },
    backlogItem: { type: Object, default: null },
    mode: { type: String, default: 'create', validator: (v) => ['create', 'view'].includes(v) }
  },
  emits: ['close', 'po-created'],
  setup(props, { emit }) {
    const { t } = useI18n()

    const form = ref({})
    const submitting = ref(false)
    const submitError = ref('')
    const po = ref(null)
    const loading = ref(false)
    const loadError = ref('')
    const today = ref(toDateString(new Date()))

    const shortage = computed(() => {
      const item = props.backlogItem
      return item ? Math.max(0, item.quantity_needed - item.quantity_available) : 0
    })

    const formTotal = computed(() => (Number(form.value.quantity) || 0) * (Number(form.value.unit_cost) || 0))

    const canSubmit = computed(() => {
      const f = form.value
      return !submitting.value &&
        !!(f.supplier_name || '').trim() &&
        Number(f.quantity) >= 1 &&
        f.unit_cost !== '' && f.unit_cost != null && Number(f.unit_cost) >= 0 &&
        !!f.expected_delivery_date
    })

    const money = (n) => `$${(Number(n) || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

    const resetForm = () => {
      const d = new Date()
      today.value = toDateString(d)
      d.setDate(d.getDate() + 14)
      form.value = {
        supplier_name: '',
        quantity: Math.max(1, shortage.value),
        unit_cost: '',
        expected_delivery_date: toDateString(d),
        notes: ''
      }
      submitError.value = ''
      submitting.value = false
    }

    const errorText = (err) => {
      const detail = err?.response?.data?.detail
      if (typeof detail === 'string') return detail
      if (Array.isArray(detail)) return detail.map(d => d.msg).join('; ')
      return err?.message || t('purchaseOrder.genericError')
    }

    const loadPO = async () => {
      loading.value = true
      loadError.value = ''
      po.value = null
      try {
        po.value = await api.getPurchaseOrderByBacklogItem(props.backlogItem.id)
      } catch (err) {
        console.error('Failed to load purchase order', err)
        loadError.value = err?.response?.status === 404 ? t('purchaseOrder.notFound') : errorText(err)
      } finally {
        loading.value = false
      }
    }

    const submit = async () => {
      if (!canSubmit.value) return
      submitting.value = true
      submitError.value = ''
      const f = form.value
      try {
        const created = await api.createPurchaseOrder({
          backlog_item_id: props.backlogItem.id,
          supplier_name: f.supplier_name.trim(),
          quantity: Number(f.quantity),
          unit_cost: Number(f.unit_cost),
          expected_delivery_date: f.expected_delivery_date,
          notes: (f.notes || '').trim() || null
        })
        emit('po-created', created)
      } catch (err) {
        console.error('Failed to create purchase order', err)
        submitError.value = errorText(err)
      } finally {
        submitting.value = false
      }
    }

    const close = () => emit('close')

    // Reset (create) or fetch (view) every time the modal opens
    watch(() => props.isOpen, (open) => {
      if (!open) return
      if (props.mode === 'view' && props.backlogItem) loadPO()
      else resetForm()
    }, { immediate: true })

    const onKeydown = (e) => {
      if (e.key === 'Escape' && props.isOpen) close()
    }
    onMounted(() => document.addEventListener('keydown', onKeydown))
    onBeforeUnmount(() => document.removeEventListener('keydown', onKeydown))

    return {
      t, form, today, shortage, formTotal, canSubmit, money,
      submitting, submitError, po, loading, loadError, submit, close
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
  padding: 1.25rem 1.5rem;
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
  padding: 1.5rem;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem 1.5rem;
}

.info-grid.summary {
  padding: 1rem;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  margin-bottom: 1.5rem;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  min-width: 0;
}

.info-item.full {
  grid-column: 1 / -1;
}

.info-label {
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
}

.info-value {
  font-size: 0.938rem;
  color: #0f172a;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.info-value.mono {
  font-family: 'Monaco', 'Courier New', monospace;
}

.info-value.shortage {
  color: #dc2626;
  font-weight: 700;
}

.info-value.notes {
  white-space: pre-wrap;
}

.status-badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 600;
  background: #dbeafe;
  color: #1e40af;
}

.po-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-row {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
  min-width: 0;
}

.form-group label {
  font-size: 0.813rem;
  font-weight: 600;
  color: #334155;
}

.po-input {
  width: 100%;
  box-sizing: border-box;
  padding: 0.625rem 0.75rem;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  font-size: 0.875rem;
  font-family: inherit;
  color: #0f172a;
  background: white;
}

.po-input:focus {
  outline: none;
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.15);
}

textarea.po-input {
  resize: vertical;
}

.total-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.75rem 1rem;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
}

.total-value {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
}

.po-error {
  padding: 0.75rem 1rem;
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 8px;
  color: #991b1b;
  font-size: 0.875rem;
}

.po-state {
  color: #64748b;
  text-align: center;
  padding: 2rem 0;
}

.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  border: 0;
  padding: 0;
}

.modal-footer {
  padding: 1rem 1.5rem;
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

@media (max-width: 480px) {
  .info-grid,
  .form-row {
    grid-template-columns: 1fr;
  }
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
