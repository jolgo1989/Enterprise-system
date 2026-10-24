import { apiGet } from "./api.client.js";

// Calls the protected endpoint of a module. The backend answers 403 if the
// user's role does not include that module, whatever the interface shows.
export function openModule(moduleKey, accessToken) {
  return apiGet(`/api/${moduleKey}/status`, accessToken);
}
