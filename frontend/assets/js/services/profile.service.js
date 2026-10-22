import { API_BASE_URL } from "../config.js";

// Asks the backend who the current user is. The backend verifies the access token
// and reads the profile (including the role) from the database.
export async function getMyProfile(accessToken) {
  try {
    const response = await fetch(`${API_BASE_URL}/api/me`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    });

    if (!response.ok) {
      return { ok: false, status: response.status };
    }

    const profile = await response.json();
    return { ok: true, profile };
  } catch (error) {
    console.error("getMyProfile failed:", error);
    return { ok: false, status: 0 };
  }
}
