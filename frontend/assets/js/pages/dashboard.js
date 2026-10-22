import { getCurrentSession, logoutUser } from "../services/auth.service.js";
import { getMyProfile } from "../services/profile.service.js";
import { showMessage, setLoading } from "../ui.js";
import { initThemeToggle } from "../theme.js";
import { initMotion } from "../motion.js";

const LOGIN_URL = "/index.html?v=3";

const ROLE_LABELS = {
  pending: "Pendiente de asignación",
  seller: "Vendedor",
  warehouse: "Almacén",
  manager: "Gerente",
  admin: "Administrador",
};

const dashboard = document.getElementById("dashboard");
const greeting = document.getElementById("greeting");
const roleBadge = document.getElementById("role-badge");
const logoutButton = document.getElementById("logout-button");

async function init() {
  const session = await getCurrentSession();
  if (!session) {
    window.location.replace(LOGIN_URL);
    return;
  }

  const result = await getMyProfile(session.access_token);

  if (result.ok) {
    greeting.textContent = `Hola, ${result.profile.full_name}`;
    roleBadge.textContent = ROLE_LABELS[result.profile.role] ?? result.profile.role;

    if (result.profile.role === "pending") {
      showMessage(
        "info",
        "Tu cuenta fue creada correctamente. Un administrador debe asignarte un rol para habilitar los módulos."
      );
    }
  } else if (result.status === 401) {
    // The backend rejected the token: end the session and ask for a new login.
    await logoutUser();
    window.location.replace(LOGIN_URL);
    return;
  } else {
    const fallbackName = session.user.user_metadata?.full_name;
    greeting.textContent = fallbackName ? `Hola, ${fallbackName}` : "Hola";
    roleBadge.textContent = "No disponible";
    showMessage(
      "error",
      result.status === 0
        ? "No se pudo conectar con el servidor. Comprueba que el backend esté encendido."
        : "No se pudo cargar tu perfil. Recarga la página."
    );
  }

  dashboard.hidden = false;
  initMotion();
}

logoutButton.addEventListener("click", async () => {
  setLoading(logoutButton, true, "Cerrando...");
  await logoutUser();
  // Leave the page even if the server call failed; the local session is cleared.
  window.location.replace(LOGIN_URL);
});

initThemeToggle();
init();
