// Public values: safe to ship to the browser. Row Level Security protects the data.
// NEVER put the secret key (sb_secret_...) in any frontend file.
export const SUPABASE_URL = "https://dulfoqvtjlnyxzqbwlpp.supabase.co";
export const SUPABASE_PUBLISHABLE_KEY = "sb_publishable_kJEV6LcEua1VPh8vwrwoxQ_jmSFFpXu";
// export const API_BASE_URL = "http://localhost:8000";

// API address: the local backend while developing, the deployed backend otherwise.
const isLocal = ["localhost", "127.0.0.1"].includes(window.location.hostname);

export const API_BASE_URL = isLocal ? "http://localhost:8000" : "https://YOUR-API.example.com"; // your deployed backend, no trailing slash
