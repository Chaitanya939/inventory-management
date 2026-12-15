<template>
  <aside
    class="sidebar"
    :class="{ collapsed, drawer, 'drawer-open': drawer && open }"
    :aria-label="t('nav.companyName')"
    :aria-hidden="drawer && !open ? 'true' : null"
    :inert="drawer && !open"
  >
    <div class="sidebar-brand">
      <span class="brand-mark" aria-hidden="true">{{ initial }}</span>
      <div class="brand-text">
        <span class="brand-name">{{ t('nav.companyName') }}</span>
        <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
      </div>
    </div>

    <nav class="sidebar-nav">
      <router-link
        v-for="item in items"
        :key="item.to"
        :to="item.to"
        class="nav-item"
        :title="item.label"
        :aria-label="item.label"
      >
        <svg
          class="nav-icon"
          viewBox="0 0 24 24"
          aria-hidden="true"
          fill="none"
          stroke="currentColor"
          stroke-width="1.75"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path :d="item.icon" />
        </svg>
        <span class="nav-label">{{ item.label }}</span>
      </router-link>
    </nav>

    <div class="sidebar-footer">
      <slot name="footer" />
      <button
        class="collapse-toggle"
        type="button"
        :aria-expanded="!collapsed"
        :aria-label="collapsed ? t('nav.expandSidebar') : t('nav.collapseSidebar')"
        :title="collapsed ? t('nav.expandSidebar') : t('nav.collapseSidebar')"
        @click="$emit('toggle')"
      >
        <svg
          class="toggle-icon"
          viewBox="0 0 24 24"
          aria-hidden="true"
          fill="none"
          stroke="currentColor"
          stroke-width="1.75"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path d="M15 6l-6 6 6 6" />
        </svg>
        <span class="nav-label">{{ collapsed ? t('nav.expand') : t('nav.collapse') }}</span>
      </button>
    </div>
  </aside>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from '../composables/useI18n'

defineProps({
  collapsed: { type: Boolean, default: false },
  // Phone layout: render as an off-canvas drawer, slid in when `open`.
  drawer: { type: Boolean, default: false },
  open: { type: Boolean, default: false }
})
defineEmits(['toggle'])

const { t } = useI18n()

const initial = computed(() => (t('nav.companyName') || 'C').charAt(0).toUpperCase())

// "Reports" has no i18n key in the app, so the label stays a literal like the old top nav.
const items = computed(() => [
  { to: '/', label: t('nav.overview'), icon: 'M3 3h7v9H3z M14 3h7v5h-7z M14 12h7v9h-7z M3 16h7v5H3z' },
  { to: '/inventory', label: t('nav.inventory'), icon: 'M21 8l-9-5-9 5 9 5 9-5z M3 8v8l9 5 9-5V8' },
  { to: '/orders', label: t('nav.orders'), icon: 'M8 6h13 M8 12h13 M8 18h13 M3 6h.01 M3 12h.01 M3 18h.01' },
  { to: '/restocking', label: t('nav.restocking'), icon: 'M21 12a9 9 0 1 1-3-6.7 M21 4v5h-5' },
  { to: '/spending', label: t('nav.finance'), icon: 'M3 7h18v12H3z M3 7l2-3h14l2 3 M16 13h2' },
  { to: '/demand', label: t('nav.demandForecast'), icon: 'M3 17l6-6 4 4 8-8 M15 7h6v6' },
  { to: '/reports', label: 'Reports', icon: 'M7 3h8l4 4v14H7z M15 3v4h4 M10 12h6 M10 16h6' }
])
</script>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  z-index: 50;
  min-width: 0;
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 64px;
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--color-border);
  flex: none;
}

.brand-mark {
  width: 36px;
  height: 36px;
  flex: none;
  border-radius: var(--radius-sm);
  background: var(--color-primary);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: var(--text-base);
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.brand-name {
  font-size: var(--text-base);
  font-weight: 700;
  color: var(--color-heading);
  letter-spacing: -0.025em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-subtitle {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-nav {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-4) var(--space-3);
  overflow-y: auto;
  overflow-x: hidden;
}

.nav-item,
.collapse-toggle {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-sm);
  color: var(--color-text-muted);
  text-decoration: none;
  font-family: inherit;
  font-size: var(--text-base);
  font-weight: 500;
  background: none;
  border: none;
  cursor: pointer;
  width: 100%;
  white-space: nowrap;
  transition: background var(--transition), color var(--transition);
}

.nav-item:hover,
.collapse-toggle:hover {
  background: var(--color-hover);
  color: var(--color-heading);
}

.nav-item.router-link-exact-active {
  background: var(--color-primary-soft);
  color: var(--color-primary);
}

.nav-item:focus-visible,
.collapse-toggle:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.nav-icon,
.toggle-icon {
  width: 20px;
  height: 20px;
  flex: none;
}

.toggle-icon {
  transition: transform var(--transition);
}

.sidebar-footer {
  flex: none;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3);
  border-top: 1px solid var(--color-border);
}

/* Rehomed top-bar utilities: full width, menus open upward over the content column.
   Slot content carries the parent scope id, so these rules reach it through :deep. */
.sidebar-footer :deep(.language-button),
.sidebar-footer :deep(.profile-button) {
  width: 100%;
  min-height: 40px;
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-sm);
  gap: var(--space-3);
}

.sidebar-footer :deep(.profile-name) {
  flex: 1;
  text-align: left;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-footer :deep(.language-label) {
  flex: 1;
  text-align: left;
}

.sidebar-footer :deep(.dropdown-menu) {
  top: auto;
  bottom: calc(100% + var(--space-2));
  left: 0;
  right: auto;
}

.sidebar.collapsed .brand-text,
.sidebar.collapsed .nav-label {
  display: none;
}

.sidebar.collapsed .sidebar-brand {
  justify-content: center;
  padding: 0;
}

.sidebar.collapsed .nav-item,
.sidebar.collapsed .collapse-toggle {
  justify-content: center;
  padding: 0;
}

.sidebar.collapsed .toggle-icon {
  transform: rotate(180deg);
}

.sidebar.collapsed .sidebar-footer :deep(.language-button),
.sidebar.collapsed .sidebar-footer :deep(.profile-button) {
  justify-content: center;
  padding: var(--space-2) 0;
}

.sidebar.collapsed .sidebar-footer :deep(.language-label),
.sidebar.collapsed .sidebar-footer :deep(.profile-name),
.sidebar.collapsed .sidebar-footer :deep(.chevron) {
  display: none;
}

/* Below 900px the shell forces the rail (and a drawer on phone), so the toggle does nothing. */
@media (max-width: 900px) {
  .collapse-toggle {
    display: none;
  }
}

/* Phone drawer: fixed off-canvas panel, above the filter bar (90) and below modals (1000+).
   Only transform and visibility animate. Menus open upward and stay inside the drawer width. */
.sidebar.drawer {
  position: fixed;
  top: 0;
  left: 0;
  bottom: 0;
  height: 100dvh;
  width: min(280px, 85vw);
  z-index: 950;
  box-shadow: var(--shadow-md);
  transform: translateX(-100%);
  visibility: hidden;
  transition: transform var(--transition), visibility var(--transition);
}

.sidebar.drawer.drawer-open {
  transform: translateX(0);
  visibility: visible;
}

.sidebar.drawer .sidebar-footer :deep(.dropdown-menu) {
  max-width: calc(100% - 0px);
  min-width: 0;
  width: 100%;
}

@media (prefers-reduced-motion: reduce) {
  .nav-item,
  .collapse-toggle,
  .toggle-icon,
  .sidebar.drawer {
    transition: none;
  }
}
</style>
