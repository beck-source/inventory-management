<script setup>
defineProps({
  name: { type: String, required: true }
})
</script>

<template>
  <svg
    class="nav-icon"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.75"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
  >
    <!-- overview: 2x2 grid -->
    <template v-if="name === 'overview'">
      <rect x="3.5" y="3.5" width="7" height="7" rx="1.5" />
      <rect x="13.5" y="3.5" width="7" height="7" rx="1.5" />
      <rect x="3.5" y="13.5" width="7" height="7" rx="1.5" />
      <rect x="13.5" y="13.5" width="7" height="7" rx="1.5" />
    </template>
    <!-- inventory: box -->
    <template v-else-if="name === 'inventory'">
      <path d="M21 8l-9-5-9 5v8l9 5 9-5V8z" />
      <path d="M3.5 7.5L12 12.5l8.5-5" />
      <path d="M12 12.5V21" />
    </template>
    <!-- orders: clipboard list -->
    <template v-else-if="name === 'orders'">
      <rect x="5" y="4" width="14" height="17" rx="2" />
      <path d="M9 4V3h6v1" />
      <path d="M9 10h6M9 14h6M9 18h3" />
    </template>
    <!-- restocking: circular arrows -->
    <template v-else-if="name === 'restocking'">
      <path d="M20 11a8 8 0 00-14.5-4.5L4 8" />
      <path d="M4 4v4h4" />
      <path d="M4 13a8 8 0 0014.5 4.5L20 16" />
      <path d="M20 20v-4h-4" />
    </template>
    <!-- finance: banknote -->
    <template v-else-if="name === 'finance'">
      <rect x="3" y="6" width="18" height="12" rx="2" />
      <circle cx="12" cy="12" r="2.5" />
      <path d="M6.5 9.5v.01M17.5 14.5v.01" />
    </template>
    <!-- demand: trend line -->
    <template v-else-if="name === 'demand'">
      <path d="M3 17l6-6 4 4 8-8" />
      <path d="M15 7h6v6" />
    </template>
    <!-- reports: document with bars -->
    <template v-else-if="name === 'reports'">
      <path d="M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V8l-5-5z" />
      <path d="M14 3v5h5" />
      <path d="M9 17v-3M12 17v-5M15 17v-2" />
    </template>
    <!-- menu: hamburger -->
    <template v-else-if="name === 'menu'">
      <path d="M4 6h16M4 12h16M4 18h16" />
    </template>
    <!-- chevron pointing left; flipped with CSS for the expand state -->
    <template v-else-if="name === 'chevron-left'">
      <path d="M14.5 6l-6 6 6 6" />
    </template>
    <!-- close -->
    <template v-else-if="name === 'close'">
      <path d="M6 6l12 12M18 6L6 18" />
    </template>
  </svg>
</template>

<style scoped>
.nav-icon {
  width: 1.25rem;
  height: 1.25rem;
  flex-shrink: 0;
}
</style>
