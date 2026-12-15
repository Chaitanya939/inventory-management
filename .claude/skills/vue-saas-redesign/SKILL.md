---
name: vue-saas-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface - a collapsible vertical sidebar on the left replacing the top navigation bar, a consistent spacing/color/type token system, and a polished professional look. Use this skill whenever the user wants to modernize, restyle, or "make it look like a real SaaS app", move navigation from a top bar or horizontal tabs to a left sidebar, add a collapsible sidebar, or clean up inconsistent spacing and styling in a Vue 3 project, even if they never say "sidebar" or "redesign" explicitly.
---

# Vue 3 SaaS redesign

Turn a Vue 3 app with a top navigation bar into a SaaS-style layout: a vertical sidebar on the left that collapses to an icon rail, a shared token system for spacing, color, radius and shadow, and a calm professional finish. The point is a visual and structural refresh. Behavior stays exactly as it is.

## Ground rules

These exist because redesigns fail by quietly breaking things, not by looking bad.

- **Behavior is frozen.** Do not change routes, API calls, props, emitted events, composables, i18n keys or data shapes. Reuse the existing nav labels and translation function instead of hard-coding text.
- **Keep the existing palette.** Extract the colors the app already uses into tokens rather than inventing a new brand. If the user explicitly asks for a new palette, that overrides this.
- **Follow the project's own rules first.** Read `CLAUDE.md` and any design-system notes before touching code. If they require delegating `.vue` edits to a specialist agent, forbid emojis, pin a registry, or define colors, obey them. Treat the target repo as possibly public: add no new dependencies, hostnames or credentials.
- **No new dependencies.** Icons are small inline SVGs written into the component. An icon library or UI kit adds weight and a supply-chain surface for a job a dozen `<path>` elements can do.
- **Preserve file line endings.** A wrong line ending makes git show every line as changed and buries the redesign. Check each file before editing (`od -c file | head`, or compare `wc -l` with the count of `\r`). Be careful with the tools: `sed -i` under Git Bash and the Write tool both emit LF, which silently converts a CRLF file. Prefer a small Node or Python script that reads, replaces and writes with explicit `\r\n` (do not assume Python is installed), and re-check the endings of every file you touched. Finish with `git diff --stat`: a redesign diff should be proportionate, not thousands of lines per file.
- **Match the file you are editing.** If `App.vue` uses the Options-style `setup()`, write `setup()`; do not introduce `<script setup>` into it. Reuse existing class names (such as an existing `.main-content`) instead of adding a parallel `.page`. If a nav label is a hard-coded string with no translation key, keep it as is and flag it in your report rather than inventing a key.

## Workflow

### 1. Discover before editing

Read, do not guess. Find and note:

- The app shell: usually `App.vue`, plus `main.js` for the router.
- The nav items: their routes, labels (and the i18n function that produces them), and the active-link logic.
- Everything else living in the top bar: language switcher, profile menu, search, notification bell. These must be rehomed, not dropped.
- Global bars that sit under the top nav: a filter bar, breadcrumb, banner. Note any `position: sticky` or hard-coded `top: 70px` that assumes the old header height.
- Where shared styling lives (global `<style>` in `App.vue`, a `styles/` folder) versus per-view scoped styles. Large views often carry hundreds of lines of scoped CSS.
- The colors, font, radius and shadow values already in use.
- Dropdowns, popovers and modals and their z-index values. List them all; you will pick the sidebar's z-index from this list.

### 2. Create design tokens

Define CSS custom properties once on `:root` in the global stylesheet. Map them from values the app already uses. Use the scale in `references/patterns.md` (4px-based spacing, radius, shadow, type, sidebar width). Then replace hard-coded values in the **shell and shared global classes** (cards, page headers, tables, badges, buttons, inputs) with tokens.

Do not mass-rewrite every view's scoped CSS. It is risky and rarely needed: once the shared classes and page container are consistent, most views inherit the new look. Touch a view's scoped styles only where it visibly fights the new layout (fixed widths, its own max-width, hard-coded offsets from the old header).

### 3. Build the sidebar shell

Replace the top bar with a left sidebar using the patterns in `references/patterns.md`. The essentials:

- App shell is a two-column layout: sidebar plus a scrolling content column. The content column holds the page container with a sensible max-width and consistent padding.
- Sidebar has a brand block at the top, the nav list in the middle, and utilities (language switcher, profile menu) at the bottom.
- Each nav item has an inline SVG icon and its label. Active state follows the router, not hand-written path comparisons where `router-link-active` or `aria-current` already works.
- A toggle button collapses it to an icon rail and back. Persist the choice in `localStorage` inside a `try/catch`, since storage can be unavailable.
- Collapsed items keep an accessible name (`aria-label` and `title`) because the visible label is hidden.
- Make it responsive in three tiers, because "responsive" to most people means the app adapts to a phone, not just shrinks:
  - Wide (above ~900px): full sidebar or the user's chosen rail, with the toggle.
  - Medium (~641 to 900px): force the icon rail so content keeps usable width, and hide the toggle since it would do nothing.
  - Narrow (~640px and below): no persistent sidebar. Show a slim top bar with a hamburger button (and the brand), and open the sidebar as an off-canvas drawer with a dim overlay. Close it on overlay click, Escape, and route change, trap nothing, and set `aria-expanded` on the hamburger. Lock body scroll while it is open. A permanent 68px rail on a phone eats a fifth of the screen and reads as not responsive.
  Bind the layout to an "effective" state so a resize never overwrites the user's stored preference.
- Respect `prefers-reduced-motion`; animate only width and opacity.

### 4. Fix what the move breaks

Moving navigation always shifts other things. Check each:

- **Utility menus.** A profile or language dropdown that opened downward from the top bar will clip or run off-screen from the sidebar footer. Make it open upward (or to the right), and make sure no ancestor has `overflow: hidden` clipping it; put `overflow-y: auto` on the nav list only, not on the whole sidebar. You can restyle a child component's dropdown without editing the child: slotted content carries the parent's scope id, so a rule such as `.sidebar-footer :deep(.dropdown-menu) { top: auto; bottom: ...; left: 0; right: auto; }` reaches it. In the collapsed rail, hide the trigger's text, name and chevron, and make sure the menu is still reachable.
- **Accessible names on rehomed utilities.** Once labels are hidden in the rail, an icon-only trigger has no name (a profile button may read as just initials). Add `aria-label` and `title` to those trigger buttons, plus `aria-haspopup` and `aria-expanded`. This is a small markup edit to the child component and is worth making.
- **Sticky offsets.** Any `top: 70px` or similar tied to the old header becomes wrong. Replace with `top: 0` or a token.
- **Global bars.** A filter bar that sat under the header now belongs at the top of the content column.
- **Layers.** Modals and overlays must sit above the sidebar. From the z-index list you made, pick a sidebar value below the lowest overlay and above ordinary content, and check it against any sticky bar.
- **Narrow-width overflow.** Narrowing the content column exposes layout bugs that were already there (fixed-width children, two-column grids with `1fr 1fr`, bars that cannot wrap). Fix those at the source: let flex rows wrap, add `min-width: 0`, and use `repeat(auto-fit, minmax(min(100%, 280px), 1fr))` for grids. This is the one case where editing a view's scoped CSS is expected.
- **Page headers.** Give every view's title block the same spacing so pages feel like one product.

### 5. Verify in a real browser

A clean build does not prove a layout works. Run the dev server and look.

- Install dependencies if needed, then run the project's build before and after, and fix any errors or new warnings.
- Visit every route. Check at about 1440px, 1024px, 800px and 390px (phone), with the sidebar expanded and collapsed, and the drawer open and closed on the phone width. Look at the screenshots: metrics can pass while a KPI row leaves one orphan card, a chart label is clipped, or a table is cut off. Grids of KPI cards should pick a minimum card width that lets the real card count fit on one row at desktop width.
- Browser tools may report a viewport that differs from the size you asked for (for example when the browser has a zoom level). Read `innerWidth` and `devicePixelRatio` and judge the layout by the real `innerWidth`.
- At about 800px, test every route for horizontal overflow: `document.documentElement.scrollWidth > document.documentElement.clientWidth`. If it overflows, find the culprit with `getBoundingClientRect().right` on elements. This check finds the latent bugs the narrower layout exposes.
- Open the utility menus in both sidebar states and confirm they stay inside the viewport.
- Click through nav, toggle the sidebar, reload to confirm the collapsed state persists.
- Read the console for new errors, and separate them from errors that were already there (compare against the untouched app).

If browser tooling (Playwright or similar) is available, use it and take screenshots, and work in your own tab since the browser may be shared. Playwright may save screenshots into a `.playwright-mcp` folder inside the repo whatever path you asked for; move them out and delete them so they do not end up committed. If no browser tooling is available, say plainly that visual verification was not done.

Things this process does not cover well, so name them in your report if you did not test them: other locales with longer labels, keyboard navigation and focus order, and reduced-motion behavior.

## Reporting back

Summarize what changed in the shell, which tokens were introduced, which views needed scoped-style fixes and why, and anything not verified. Mention anything deliberately left alone, such as view-level CSS that still uses hard-coded colors, so the user knows what a follow-up pass would cover.
