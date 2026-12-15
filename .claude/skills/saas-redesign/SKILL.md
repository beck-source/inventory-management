---
name: saas-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface - a vertical navigation sidebar on the left instead of a top nav bar, a consistent spacing/type/color system, and a polished professional look. Use this skill whenever the user wants to modernize, restyle, refresh, or "make more professional" a Vue app, asks for a sidebar or left-hand navigation, wants a dashboard/admin-panel look, or complains about inconsistent spacing, cramped layouts, or a dated top-nav design, even if they never say "SaaS".
---

# SaaS-style redesign for Vue 3 apps

Turn an existing Vue 3 app into a modern SaaS interface: left sidebar navigation, one consistent design system, polished components. This is a **visual and layout** change. Routes, data loading, API calls, i18n keys, and component logic must keep working exactly as before, because the user wants the same app looking better, not a different app.

The work has five phases. Do them in order; each one makes the next cheaper.

## 1. Survey before touching anything

Find out what exists so the redesign extends it instead of fighting it.

- Read the project's `CLAUDE.md` / contributing docs for UI rules (palette, "no emojis", which agent or skill must handle `.vue` files). Those rules win over this skill's defaults.
- Locate the **app shell** (usually `App.vue`): the top nav, any filter bar, and the `<router-view>` wrapper.
- Locate **global styles** (an unscoped `<style>` in `App.vue`, or `src/assets/*.css`). Shared classes such as cards, tables, badges and stat tiles are where most of the polish lives, since every view inherits them.
- List the routes (`router.js` / `main.js`) and the views. Note which strings go through i18n.
- Run `python .claude/skills/saas-redesign/scripts/audit_styles.py <src-dir>` to see which colors, font sizes and spacing values are actually in use. The long tail of one-off values is the inconsistency you are about to remove.
- Note what is in the top bar besides links (language switcher, profile menu, search, filters). Each needs a new home.

## 2. Establish design tokens first

Put tokens in one place (`:root` in the global stylesheet) before restyling anything. Consistency comes from every component drawing from the same small set of values, not from careful eyeballing. See `references/design-tokens.md` for the default scale; adapt colors to the app's existing palette so the brand does not change unexpectedly.

Then replace hard-coded values in the **shared/global** classes with the tokens. Only touch scoped view styles where they clash with the new shell (fixed widths, their own page padding, sticky offsets tied to the old 70px header).

## 3. Build the sidebar shell

Replace the top nav with a vertical sidebar. Layout: CSS Grid on `.app` with a fixed-width sidebar column and a `minmax(0, 1fr)` content column (the `minmax(0, ...)` stops wide tables from stretching the page).

Sidebar contents, top to bottom:
1. **Brand** block (name, optional subtitle), using the existing i18n strings.
2. **Primary navigation** as a `<nav aria-label>` list of `router-link`s. Keep the existing links, labels and order; group them under small section labels only if it clarifies a long list.
3. **Footer** area for the utilities that used to sit in the top bar (language switcher, profile menu), so the content area is not crowded.

Each nav item gets a small inline SVG icon (24px viewBox, `currentColor`, stroke 1.75) beside the label. Use inline SVG, not an icon dependency and not emoji; both keep the bundle and the visual language clean. Put icons in a small `NavIcon`-style component or a map so adding a route later is one line.

Active state: tinted background plus an accent color on text and icon, driven by `router-link-active` / `aria-current="page"` rather than hand-rolled `$route.path` comparisons, so nested routes highlight correctly. Provide visible `:focus-visible` rings and a hover state.

Content column: a slim page container with a max width, consistent horizontal padding, and the existing filter bar restyled as a toolbar at the top of the content, not inside the sidebar, because filters act on page data.

**Responsive:** below about 900px the sidebar becomes an off-canvas drawer opened by a hamburger button in a slim top bar, with a backdrop and Escape-to-close. Close it on route change. A SaaS layout that breaks on a laptop split-screen or phone reads as unfinished.

## 4. Polish the shared components

Apply the tokens to the shared building blocks, in this order of payoff:
- **Page header**: one title size and weight, muted description, fixed gap below.
- **Cards**: one radius, a 1px border, at most a faint shadow; consistent inner padding. Section titles inside cards share one style.
- **Stat tiles**: label small and muted, value large with tight letter-spacing.
- **Tables**: sticky or clearly separated header row, small uppercase muted header text, row hover, right-aligned numbers with tabular figures, generous but consistent cell padding.
- **Buttons, inputs, selects, badges**: shared height and radius; primary vs. secondary vs. quiet variants; badge colors keep the app's existing semantic mapping (green/blue/yellow/red) at soft-tint strength.
- **Modals and dropdowns**: same radius/shadow as cards, backdrop with slight blur or dim.
- **States**: loading, empty and error messages get one consistent treatment.

Prefer changing the shared class once over editing every view. If a view needs a change, make the smallest scoped edit that removes the conflict.

## 5. Verify like a user

A redesign that builds but looks wrong has not worked. Check it:
1. `npm run build` passes with no new warnings.
2. Start the dev server and open **every route**. Look for: content hidden behind the sidebar, double scrollbars, sticky elements offset for the old header, tables overflowing, modals clipped.
3. Check at roughly 1440px and 390px wide. Exercise the mobile drawer.
4. Switch language if the app has i18n: longer labels (e.g. Japanese, German) must not wrap badly or overflow the sidebar.
5. Tab through the sidebar with the keyboard.
6. Take before/after screenshots when a browser tool is available, and re-run the audit script to show the reduction in one-off values.

## Guardrails

- **Do not change behavior.** No route, prop, API, store, or i18n-key renames. New visible strings (e.g. a "Menu" button label) go through i18n in every locale.
- **No new dependencies** unless the user asks. CSS variables and inline SVG are enough.
- **Respect project rules** found in the survey (for example, delegating `.vue` edits to a designated agent, or banning emoji).
- **Keep keys stable** in `v-for` and avoid index keys when you restructure the nav.
- **Work on a branch** or otherwise keep the change reviewable; a redesign touches many files and the user should be able to discard it.
- Add a short comment where a style exists for a non-obvious reason (a `minmax(0, 1fr)`, a z-index layering, a breakpoint tied to the drawer).

## Reporting back

Finish with: what changed in the shell, the tokens introduced, the shared classes restyled, anything deliberately left alone (and why), and the checks you ran with their results. Say plainly what you could not verify, for example if no browser was available.
