import { apiGet, apiPatch, apiPost } from "./api.client.js";

const BASE = "/api/erp/products";

// Reading needs ERP access. Creating, editing and adjusting stock also need the
// "products:write" permission. The backend answers 403 otherwise.
export function listProducts({ search = "", includeInactive = false, limit, offset }, accessToken) {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
    include_inactive: String(includeInactive),
  });
  if (search) params.set("search", search);
  return apiGet(`${BASE}?${params}`, accessToken);
}

export function createProduct(data, accessToken) {
  return apiPost(BASE, data, accessToken);
}

export function updateProduct(id, data, accessToken) {
  return apiPatch(`${BASE}/${encodeURIComponent(id)}`, data, accessToken);
}

export function adjustStock(id, delta, reason, accessToken) {
  return apiPost(`${BASE}/${encodeURIComponent(id)}/stock`, { delta, reason }, accessToken);
}
