// Shared by the Restocking and Orders views.
// Submitted restocking orders live in the browser because the API has no
// endpoint for creating orders, so they persist per browser only.
export const SUBMITTED_ORDERS_KEY = 'restocking-submitted-orders'

// localStorage's own 'storage' event does not fire in the tab that wrote the
// value, so the Restocking view dispatches this event for the Orders view.
export const ORDER_SUBMITTED_EVENT = 'restocking-order-submitted'

// A missing or corrupt value is treated as an empty list so one bad write
// cannot break ordering for good.
export function readSubmittedOrders() {
  try {
    const parsed = JSON.parse(localStorage.getItem(SUBMITTED_ORDERS_KEY))
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export function appendSubmittedOrder(order) {
  localStorage.setItem(SUBMITTED_ORDERS_KEY, JSON.stringify([...readSubmittedOrders(), order]))
  window.dispatchEvent(new CustomEvent(ORDER_SUBMITTED_EVENT))
}
