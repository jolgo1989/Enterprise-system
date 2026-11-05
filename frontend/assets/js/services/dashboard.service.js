import { apiGet } from "./api.client.js";

// Real numbers for the main page. The backend only includes the blocks of the user's modules.
export function getDashboardSummary(accessToken) {
  return apiGet("/api/dashboard/summary", accessToken);
}
