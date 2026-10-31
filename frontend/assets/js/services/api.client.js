import { API_BASE_URL } from "../config.js";

// Sends an authenticated request to our backend.
// Always resolves to { ok: true, data } or { ok: false, status, detail }.
// status 0 means the backend could not be reached. data is null for 204 responses.
// detail is the backend's error text when it sent one (it is only shown for business rules).
async function request(method, path, accessToken, body) {
  const headers = { Authorization: `Bearer ${accessToken}` };
  const options = { method, headers };

  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, options);

    if (!response.ok) {
      return { ok: false, status: response.status, detail: await readDetail(response) };
    }

    const data = response.status === 204 ? null : await response.json();
    return { ok: true, data };
  } catch (error) {
    console.error(`${method} ${path} failed:`, error);
    return { ok: false, status: 0, detail: null };
  }
}

async function readDetail(response) {
  try {
    const body = await response.json();
    return typeof body.detail === "string" ? body.detail : null;
  } catch {
    return null;
  }
}

export function apiGet(path, accessToken) {
  return request("GET", path, accessToken);
}

export function apiPost(path, body, accessToken) {
  return request("POST", path, accessToken, body);
}

export function apiPatch(path, body, accessToken) {
  return request("PATCH", path, accessToken, body);
}

export function apiDelete(path, accessToken) {
  return request("DELETE", path, accessToken);
}
