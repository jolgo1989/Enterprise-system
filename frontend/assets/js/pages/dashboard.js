import { getCurrentSession, logoutUser, onSignedOut } from "../services/auth.service.js";
import { getMyProfile } from "../services/profile.service.js";
import { openModule } from "../services/modules.service.js";
import { getDashboardSummary } from "../services/dashboard.service.js";
import { renderModuleCards } from "../components/module-cards.js";
import { renderDashboardSummary } from "../components/dashboard-summary.js";
import { ROLE_LABELS } from "../roles.js";
import { showMessage, hideMessage, setLoading } from "../ui.js";
import { initThemeToggle } from "../theme.js";
import { initMotion } from "../motion.js";

const LOGIN_URL = "/index.html";

// Modules that already have their own page. The others still call a status endpoint.
const MODULE_PAGES = {
  crm: "/pages/crm.html",
  erp: "/pages/erp.html",
  bi: "/pages/bi.html",
  admin: "/pages/admin.html",
};

const dashboard = document.getElementById("dashboard");
const greeting = document.getElementById("greeting");
const roleBadge = document.getElementById("role-badge");
const modulesContainer = document.getElementById("modules");

// The summary tiles are created here, right above the module cards.
const summaryContainer = document.createElement("section");
summaryContainer.className = "summary-grid";
summaryContainer.setAttribute("aria-label", "Resumen");
summaryContainer.hidden = true;
modulesContainer.before(summaryContainer);

// The numbers are a nice extra: if they fail, the dashboard still works without them.
async function loadSummary(accessToken) {
  const result = await getDashboardSummary(accessToken);
  if (result.ok) renderDashboardSummary(summaryContainer, result.data);
}
const logoutButton = document.getElementById("logout-button");

async function endSessionAndLeave() {
  await logoutUser();
  window.location.replace(LOGIN_URL);
}

async function handleOpenModule(module) {
  const modulePage = MODULE_PAGES[module.key];
  if (modulePage) {
    window.location.assign(modulePage);
    return;
  }

  hideMessage();

  // Ask for the session again so the token is always the freshest one.
  const session = await getCurrentSession();
  if (!session) {
    window.location.replace(LOGIN_URL);
    return;
  }

  const result = await openModule(module.key, session.access_token);

  if (result.ok) {
    showMessage(
      "success",
      `Módulo ${module.title} disponible. Su contenido se construye en las siguientes etapas.`
    );
  } else if (result.status === 401) {
    await endSessionAndLeave();
  } else if (result.status === 403) {
    showMessage("error", "No tienes acceso a este módulo.");
  } else if (result.status === 0) {
    showMessage("error", "No se pudo conectar con el servidor. Comprueba que el backend esté encendido.");
  } else {
    showMessage("error", "No se pudo abrir el módulo. Inténtalo de nuevo.");
  }
}

async function init() {
  const session = await getCurrentSession();
  if (!session) {
    window.location.replace(LOGIN_URL);
    return;
  }

  const result = await getMyProfile(session.access_token);

  if (result.ok) {
    const { full_name: fullName, role, modules } = result.profile;

    greeting.textContent = `Hola, ${fullName}`;
    roleBadge.textContent = ROLE_LABELS[role] ?? role;
    renderModuleCards(modulesContainer, modules, handleOpenModule);
    if (modules.length > 0) loadSummary(session.access_token); // not awaited: tiles appear when ready

    if (modules.length === 0) {
      showMessage(
        "info",
        "Tu cuenta fue creada correctamente. Un administrador debe asignarte un rol para habilitar los módulos."
      );
    }
  } else if (result.status === 401) {
    // The backend rejected the token: end the session and ask for a new login.
    await endSessionAndLeave();
    return;
  } else {
    const fallbackName = session.user.user_metadata?.full_name;
    greeting.textContent = fallbackName ? `Hola, ${fallbackName}` : "Hola";
    roleBadge.textContent = "No disponible";
    renderModuleCards(modulesContainer, [], handleOpenModule);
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
  await endSessionAndLeave();
});

// If the session ends in another tab, leave this one too.
onSignedOut(() => window.location.replace(LOGIN_URL));

initThemeToggle();
init();
