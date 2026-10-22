import { SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY } from "../config.js";

function createSupabaseClient() {
  if (!window.supabase) {
    console.error("The Supabase library did not load from the CDN.");
    return null;
  }

  try {
    return window.supabase.createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
      auth: { persistSession: true, autoRefreshToken: true },
    });
  } catch (error) {
    console.error("Could not create the Supabase client. Check assets/js/config.js.", error);
    return null;
  }
}

export const supabase = createSupabaseClient();
