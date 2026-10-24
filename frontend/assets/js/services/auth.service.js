import { supabase } from "./supabase.client.js";

const ERROR_MESSAGES = {
  invalid_credentials: "Correo o contraseña incorrectos.",
  user_already_exists:
    "Ya existe una cuenta con este correo. Inicia sesión o prueba con otro correo.",
  weak_password:
    "La contraseña es demasiado débil. Usa al menos 8 caracteres, con letras y números.",
  email_address_invalid: "Ingresa un correo válido.",
  email_not_confirmed: "Debes confirmar tu correo antes de iniciar sesión.",
  signup_disabled: "El registro de nuevos usuarios está desactivado.",
  over_request_rate_limit: "Demasiados intentos. Espera unos minutos e inténtalo de nuevo.",
  over_email_send_rate_limit: "Demasiados intentos. Espera unos minutos e inténtalo de nuevo.",
};

const DEFAULT_MESSAGE = "Ocurrió un error inesperado. Inténtalo de nuevo.";
const NETWORK_MESSAGE = "No se pudo conectar con el servidor. Revisa tu conexión a internet.";
const UNAVAILABLE_MESSAGE = "El servicio de autenticación no está disponible en este momento.";

function failure(message) {
  return { ok: false, message };
}

function toFailure(error) {
  if (error && error.name === "AuthRetryableFetchError") {
    return failure(NETWORK_MESSAGE);
  }
  return failure(ERROR_MESSAGES[error && error.code] ?? DEFAULT_MESSAGE);
}

export async function registerUser({ fullName, email, password }) {
  if (!supabase) return failure(UNAVAILABLE_MESSAGE);

  try {
    const { data, error } = await supabase.auth.signUp({
      email,
      password,
      // The database trigger reads full_name. The role is never sent from here.
      options: { data: { full_name: fullName } },
    });

    if (error) return toFailure(error);

    // With email confirmations on, Supabase never reveals whether an address is
    // taken: an existing user comes back with no identities instead of an error.
    if (data.user?.identities?.length === 0) {
      return failure(ERROR_MESSAGES.user_already_exists);
    }

    // With email confirmation disabled Supabase returns a session right away.
    return { ok: true, needsEmailConfirmation: !data.session };
  } catch (error) {
    console.error("registerUser failed:", error);
    return failure(DEFAULT_MESSAGE);
  }
}

export async function loginUser({ email, password }) {
  if (!supabase) return failure(UNAVAILABLE_MESSAGE);

  try {
    const { error } = await supabase.auth.signInWithPassword({ email, password });
    if (error) return toFailure(error);
    return { ok: true };
  } catch (error) {
    console.error("loginUser failed:", error);
    return failure(DEFAULT_MESSAGE);
  }
}

export async function logoutUser() {
  if (!supabase) return failure(UNAVAILABLE_MESSAGE);

  try {
    const { error } = await supabase.auth.signOut();
    if (error) return toFailure(error);
    return { ok: true };
  } catch (error) {
    console.error("logoutUser failed:", error);
    return failure(DEFAULT_MESSAGE);
  }
}

// Reads the stored session. This is only used to decide what to show;
// real authorization is enforced by the database (RLS) and the backend.
export async function getCurrentSession() {
  if (!supabase) return null;

  try {
    const { data } = await supabase.auth.getSession();
    return data.session;
  } catch (error) {
    console.error("getCurrentSession failed:", error);
    return null;
  }
}

// Runs `callback` when the user signs out, including from another browser tab.
// The callback must not call other Supabase methods (they could deadlock).
export function onSignedOut(callback) {
  if (!supabase) return;

  supabase.auth.onAuthStateChange((event) => {
    if (event === "SIGNED_OUT") callback();
  });
}
