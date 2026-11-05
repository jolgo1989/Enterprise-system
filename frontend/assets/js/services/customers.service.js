import { apiDelete, apiGet, apiPatch, apiPost } from "./api.client.js";

const BASE = "/api/crm/customers";

// All calls need CRM access: the backend answers 403 to any role without it.
export function listCustomers({ search = "", limit, offset }, accessToken) {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  if (search) params.set("search", search);
  return apiGet(`${BASE}?${params}`, accessToken);
}

export function getCustomer(id, accessToken) {
  return apiGet(`${BASE}/${encodeURIComponent(id)}`, accessToken);
}

export function createCustomer(data, accessToken) {
  return apiPost(BASE, data, accessToken);
}

export function updateCustomer(id, data, accessToken) {
  return apiPatch(`${BASE}/${encodeURIComponent(id)}`, data, accessToken);
}

export function deleteCustomer(id, accessToken) {
  return apiDelete(`${BASE}/${encodeURIComponent(id)}`, accessToken);
}
