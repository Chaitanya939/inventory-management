# Patterns for the SaaS redesign

Reference for `vue-saas-redesign`. Adapt names and values to the app; keep the structure.

## Contents
- Design tokens
- App shell layout
- Sidebar component skeleton
- Collapse behavior and persistence
- Icons
- Shared component polish
- Common pitfalls

## Design tokens

Define on `:root` in the global stylesheet. Fill color values from what the app already uses; the values below are neutral placeholders to show the shape.

```css
:root {
  /* Color: map these to the app's existing palette */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-border: #e2e8f0;
  --color-text: #1e293b;          /* body text */
  --color-heading: #0f172a;       /* titles; many apps use two text tones */
  --color-text-muted: #64748b;
  --color-hover: #f1f5f9;         /* row and nav hover tint */
  --color-border-strong: #cbd5e1;
  --color-primary: #2563eb;
  --color-primary-soft: #eff6ff;
  --color-success: #059669;
  --color-warning: #ea580c;
  --color-danger: #dc2626;

  /* Spacing: 4px base. Use these everywhere instead of ad-hoc rem values. */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-5: 1.5rem;
  --space-6: 2rem;

  /* Shape and depth */
  --radius-sm: 6px;
  --radius-md: 10px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);

  /* Type */
  --text-xs: 0.75rem;
  --text-sm: 0.875rem;
  --text-base: 0.938rem;
  --text-lg: 1.125rem;
  --text-xl: 1.5rem;

  /* Layout */
  --sidebar-width: 248px;
  --sidebar-width-collapsed: 68px;
  --content-max-width: 1440px;
  --transition: 0.2s ease;
}
```

Why a 4px scale: the point is that two cards on different pages get the same padding without anyone remembering a number. Fewer, named values beat many near-identical ones (0.625rem, 0.65rem, 0.7rem).

## App shell layout

```vue
<div class="app-shell" :class="{ 'is-collapsed': collapsed }">
  <AppSidebar :collapsed="collapsed" @toggle="toggleSidebar" />
  <div class="app-main">
    <!-- global bars that used to sit under the header go here -->
    <main class="page"><router-view /></main>
  </div>
</div>
```

```css
.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
  transition: grid-template-columns var(--transition);
}
.app-shell.is-collapsed { grid-template-columns: var(--sidebar-width-collapsed) minmax(0, 1fr); }
.app-main { min-width: 0; }   /* lets wide tables scroll instead of stretching the grid */
.page {
  max-width: var(--content-max-width);
  margin: 0 auto;
  padding: var(--space-5) var(--space-6);
}
```

`minmax(0, 1fr)` and `min-width: 0` matter: without them a wide table pushes the whole layout sideways.

## Sidebar component skeleton

Keep the component dumb: it receives `collapsed`, emits `toggle`, and renders nav items from a list built with the app's existing translation function.

```vue
<aside class="sidebar" :class="{ collapsed }" aria-label="Primary">
  <div class="sidebar-brand">
    <span class="brand-mark" aria-hidden="true">{{ initial }}</span>
    <span class="brand-text">{{ companyName }}</span>
  </div>

  <nav class="sidebar-nav">
    <router-link v-for="item in items" :key="item.to" :to="item.to"
                 class="nav-item" :title="item.label" :aria-label="item.label">
      <svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true"
           fill="none" stroke="currentColor" stroke-width="1.75"
           stroke-linecap="round" stroke-linejoin="round">
        <path :d="item.icon" />
      </svg>
      <span class="nav-label">{{ item.label }}</span>
    </router-link>
  </nav>

  <div class="sidebar-footer">
    <!-- rehome the old top-bar utilities here -->
    <slot name="footer" />
    <button class="collapse-toggle" type="button"
            :aria-expanded="!collapsed" aria-label="Toggle sidebar" @click="$emit('toggle')">
      <!-- chevron svg, rotated when collapsed -->
    </button>
  </div>
</aside>
```

Key styling points:

```css
.sidebar {
  position: sticky; top: 0; height: 100vh;
  display: flex; flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  z-index: 50;                       /* below modals */
}
.nav-item {
  display: flex; align-items: center; gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-sm);
  color: var(--color-text-muted);
  text-decoration: none; font-size: var(--text-base); font-weight: 500;
}
.nav-item:hover { background: var(--color-bg); color: var(--color-text); }
.nav-item.router-link-exact-active { background: var(--color-primary-soft); color: var(--color-primary); }
.nav-icon { width: 20px; height: 20px; flex: none; }
.sidebar.collapsed .nav-label,
.sidebar.collapsed .brand-text { display: none; }   /* or opacity + width 0 for a smoother fade */
.nav-item:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }
```

For the home route `/`, plain `router-link-active` matches every path. Use `router-link-exact-active` or the `exact-active-class` option so Overview is not highlighted everywhere.

## Collapse behavior and persistence

```js
const KEY = 'sidebar-collapsed'
const read = () => { try { return localStorage.getItem(KEY) === '1' } catch { return false } }
const collapsed = ref(read())
const narrow = ref(window.matchMedia('(max-width: 900px)').matches)
const effective = computed(() => collapsed.value || narrow.value)   // narrow screens always show the rail

const toggleSidebar = () => {
  collapsed.value = !collapsed.value
  try { localStorage.setItem(KEY, collapsed.value ? '1' : '0') } catch { /* storage unavailable */ }
}
```

Listen to the media query `change` event in `onMounted` and remove it in `onBeforeUnmount`. Bind the shell class to `effective`, not `collapsed`, so the user's stored preference is not overwritten by a resize.

## Icons

Use stroke icons on a 24x24 viewBox with one `d` path string per item, stored beside the nav item definition. Keep stroke width and caps identical across icons so the set looks cohesive. Do not use emoji or an icon font. Examples of simple path data to start from (adjust per app):

- Overview / dashboard: `M3 3h7v9H3z M14 3h7v5h-7z M14 12h7v9h-7z M3 16h7v5H3z`
- Inventory / box: `M21 8l-9-5-9 5 9 5 9-5z M3 8v8l9 5 9-5V8`
- Orders / list: `M8 6h13 M8 12h13 M8 18h13 M3 6h.01 M3 12h.01 M3 18h.01`
- Finance / wallet: `M3 7h18v12H3z M3 7l2-3h14l2 3 M16 13h2`
- Trend / forecast: `M3 17l6-6 4 4 8-8 M15 7h6v6`
- Reports / document: `M7 3h8l4 4v14H7z M15 3v4h4 M10 12h6 M10 16h6`

## Shared component polish

Apply tokens to the classes most views already use, so the whole app lifts at once:

- **Cards:** `--color-surface`, 1px `--color-border`, `--radius-md`, `--space-5` padding, `--shadow-sm`; slightly stronger shadow on hover only if the card is interactive.
- **Page header:** one title size (`--text-xl`, weight 700, tight letter-spacing), muted subtitle, `--space-5` below.
- **Tables:** quiet header row (small caps-style labels in muted text), row hover tint, consistent cell padding, numeric columns right-aligned.
- **Badges:** one size and radius; color carries meaning (success, info, warning, danger) and text stays readable.
- **Buttons and inputs:** shared height, radius and focus ring; primary buttons use `--color-primary`.

## Common pitfalls

- Dropdown menus clipped by `overflow: hidden` on the sidebar or opening off-screen from the footer.
- Leftover `top: 70px` or `margin-top` that compensated for the old header, leaving a gap.
- A global filter bar still styled as a full-width strip under a header that no longer exists.
- Modals appearing behind the sidebar because of z-index order.
- Wide tables stretching the grid because `min-width: 0` is missing.
- Home route highlighted on every page.
- Editing view-level CSS wholesale when the shared classes would have done the job.
- Mixed line endings from editing a CRLF file with LF output.
