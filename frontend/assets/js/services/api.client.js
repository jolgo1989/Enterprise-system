import { API_BASE_URL } from "../config.js";

// Sends an authenticated GET request to our backend.
// Always resolves to { ok: true, data } or { ok: false, status }.
// status 0 means the backend could not be reached.
export async function apiGet(path, accessToken) {
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    });

    if (!response.ok) {
      return { ok: false, status: response.status };
    }

    return { ok: true, data: await response.json() };
  } catch (error) {
    console.error(`GET ${path} failed:`, error);
    return { ok: false, status: 0 };
  }
}
