import { apiGet } from "./api.client.js";

// Asks the backend who the current user is. The backend verifies the access token
// and returns the profile, the role and the modules that role can use.
export async function getMyProfile(accessToken) {
  const result = await apiGet("/api/me", accessToken);
  return result.ok ? { ok: true, profile: result.data } : result;
}
