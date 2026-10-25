import { API_BASE_URL } from "../config.js";

// Sends an authenticated request to our backend.
// Always resolves to { ok: true, data } or { ok: false, status }.
// status 0 means the backend could not be reached.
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
      return { ok: false, status: response.status };
    }

    return { ok: true, data: await response.json() };
  } catch (error) {
    console.error(`${method} ${path} failed:`, error);
    return { ok: false, status: 0 };
  }
}

export function apiGet(path, accessToken) {
  return request("GET", path, accessToken);
}

export function apiPatch(path, body, accessToken) {
  return request("PATCH", path, accessToken, body);
}
