import { apiGet } from "./api.client.js";

// Read-only indicators for the last `days` days. The backend only allows the "bi" module.
export function getOverview(days, accessToken) {
  return apiGet(`/api/bi/overview?days=${encodeURIComponent(days)}`, accessToken);
}
