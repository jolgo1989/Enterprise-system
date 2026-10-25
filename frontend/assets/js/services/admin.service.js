import { apiGet, apiPatch } from "./api.client.js";

// Both calls are admin-only: the backend answers 403 to any other role.
export function listUsers(accessToken) {
  return apiGet("/api/admin/users", accessToken);
}

export function changeUserRole(userId, role, accessToken) {
  return apiPatch(`/api/admin/users/${encodeURIComponent(userId)}/role`, { role }, accessToken);
}
