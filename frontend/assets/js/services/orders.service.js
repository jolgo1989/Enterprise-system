import { apiGet, apiPost } from "./api.client.js";

const BASE = "/api/erp/orders";

// Viewing needs ERP access. Creating needs "orders:create"; cancelling "orders:cancel".
// customerId (optional) shows only the orders of one customer.
export function listOrders({ status = "", customerId = "", limit, offset }, accessToken) {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  if (status) params.set("status", status);
  if (customerId) params.set("customer_id", customerId);
  return apiGet(`${BASE}?${params}`, accessToken);
}

export function getOrder(id, accessToken) {
  return apiGet(`${BASE}/${encodeURIComponent(id)}`, accessToken);
}

// Only product ids and quantities are sent: prices always come from the database.
export function createOrder({ customerId, notes, items }, accessToken) {
  return apiPost(BASE, { customer_id: customerId, notes, items }, accessToken);
}

export function cancelOrder(id, accessToken) {
  return apiPost(`${BASE}/${encodeURIComponent(id)}/cancel`, undefined, accessToken);
}
