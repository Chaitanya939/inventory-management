<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="initialLoading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error && !recommendations" class="error">{{ error }}</div>
    <div v-else>
      <div class="card">
        <div class="slider-header">
          <label for="budget-slider" class="slider-label">{{ t('restocking.budgetSlider') }}</label>
          <span class="slider-value">{{ formatMoney(budget) }}</span>
        </div>
        <input
          id="budget-slider"
          class="budget-slider"
          type="range"
          min="0"
          :max="maxBudget"
          step="100"
          v-model.number="budget"
        />
        <div class="slider-scale">
          <span>{{ formatMoney(0) }}</span>
          <span>{{ formatMoney(maxBudget) }}</span>
        </div>
      </div>

      <div class="stats-wrap">
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatMoney(budget) }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.plannedSpend') }}</div>
          <div class="stat-value">{{ formatMoney(totalCost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatMoney(remainingBudget) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.leadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { count: leadTimeDays }) }}</div>
        </div>
      </div>
      </div>

      <div v-if="orderSuccess" class="notice notice-success">{{ orderSuccess }}</div>
      <div v-if="error" class="error">{{ error }}</div>

      <div class="card" :class="{ refreshing: refreshing }">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommended') }} ({{ items.length }})</h3>
          <button
            class="place-order-btn"
            type="button"
            :disabled="items.length === 0 || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="items.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table class="restock-table">
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.warehouse') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.onHand') }}</th>
                <th class="num">{{ t('restocking.table.forecast') }}</th>
                <th class="num">{{ t('restocking.table.shortfall') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.sku + '|' + item.warehouse">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>{{ translateWarehouse(item.warehouse) }}</td>
                <td>
                  <span :class="['badge', trendClass(item.trend)]">{{ trendLabel(item.trend) }}</span>
                </td>
                <td class="num">{{ item.quantity_on_hand }}</td>
                <td class="num">{{ item.forecasted_demand }}</td>
                <td class="num">{{ item.shortfall }}</td>
                <td class="num">
                  <strong>{{ item.quantity }}</strong>
                  <span v-if="item.is_partial" class="badge warning partial-badge">{{ t('restocking.partial') }}</span>
                </td>
                <td class="num">{{ formatUnitCost(item.unit_cost) }}</td>
                <td class="num"><strong>{{ formatMoney(item.line_total) }}</strong></td>
                <td class="num">{{ t('restocking.days', { count: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName, translateWarehouse } = useI18n()

    const initialLoading = ref(true)
    const refreshing = ref(false)
    const submitting = ref(false)
    const error = ref(null)
    const orderSuccess = ref(null)
    const budget = ref(0)
    const maxBudget = ref(0)
    const recommendations = ref(null)

    let debounceTimer = null
    // Guards against out-of-order responses while the slider moves quickly
    let requestSeq = 0

    const items = computed(() => (recommendations.value ? recommendations.value.items || [] : []))
    const totalCost = computed(() => (recommendations.value ? recommendations.value.total_cost : 0))
    const remainingBudget = computed(() => (recommendations.value ? recommendations.value.remaining_budget : budget.value))
    const leadTimeDays = computed(() => (recommendations.value ? recommendations.value.lead_time_days : 0))

    const formatMoney = (amount) => formatCurrency(Number(amount) || 0, currentCurrency.value)
    // Unit costs carry cents (e.g. $8.75), which whole-dollar formatting would misstate
    const formatUnitCost = (amount) => formatCurrencyWithDecimals(Number(amount) || 0, currentCurrency.value, 2)

    const loadRecommendations = async () => {
      const seq = ++requestSeq
      refreshing.value = true
      try {
        const data = await api.getRestockRecommendations(budget.value)
        if (seq !== requestSeq) return
        recommendations.value = data
        error.value = null
      } catch (err) {
        if (seq !== requestSeq) return
        error.value = t('restocking.loadFailed') + ': ' + err.message
      } finally {
        if (seq === requestSeq) refreshing.value = false
      }
    }

    const init = async () => {
      try {
        // budget=0 reveals max_budget, the slider upper bound
        const data = await api.getRestockRecommendations(0)
        maxBudget.value = data.max_budget
        recommendations.value = data
      } catch (err) {
        error.value = t('restocking.loadFailed') + ': ' + err.message
      } finally {
        initialLoading.value = false
      }
    }

    watch(budget, () => {
      if (initialLoading.value) return
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, 250)
    })

    const placeOrder = async () => {
      if (submitting.value || items.value.length === 0) return
      submitting.value = true
      error.value = null
      orderSuccess.value = null
      try {
        const order = await api.placeRestockOrder(budget.value)
        orderSuccess.value = t('restocking.success', { id: order.id, days: order.lead_time_days })
      } catch (err) {
        const detail = err.response && err.response.data && err.response.data.detail
        error.value = typeof detail === 'string' ? detail : t('restocking.failed')
      } finally {
        submitting.value = false
      }
    }

    const trendClass = (trend) => {
      return ['increasing', 'decreasing', 'stable'].includes(trend) ? trend : 'info'
    }
    const trendLabel = (trend) => {
      return ['increasing', 'decreasing', 'stable'].includes(trend) ? t(`trends.${trend}`) : trend
    }

    onMounted(init)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      initialLoading,
      refreshing,
      submitting,
      error,
      orderSuccess,
      budget,
      maxBudget,
      recommendations,
      items,
      totalCost,
      remainingBudget,
      leadTimeDays,
      formatMoney,
      formatUnitCost,
      placeOrder,
      trendClass,
      trendLabel,
      translateProductName,
      translateWarehouse
    }
  }
}
</script>

<style scoped>
/*
  The four summary tiles must never wrap 3+1. Size the grid from the container
  width (not the viewport) so it adapts to the sidebar state: 4 across when
  there is room, otherwise 2x2, and a single column on phone-width containers.
*/
.stats-wrap {
  container-type: inline-size;
}

.stats-wrap .stats-grid {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

@container (max-width: 760px) {
  .stats-wrap .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@container (max-width: 480px) {
  .stats-wrap .stats-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

.slider-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.slider-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: #64748b;
}

.slider-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #0f172a;
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
  color: #64748b;
  margin-top: 0.25rem;
}

.notice {
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
  font-size: 0.938rem;
}

.notice-success {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
}

.place-order-btn {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.refreshing {
  opacity: 0.7;
  transition: opacity 0.15s;
}

.empty-state {
  text-align: center;
  padding: 2.5rem;
  color: #64748b;
  font-size: 0.938rem;
}

.restock-table {
  width: 100%;
}

.restock-table .num {
  text-align: right;
}

.partial-badge {
  margin-left: 0.5rem;
}
</style>
