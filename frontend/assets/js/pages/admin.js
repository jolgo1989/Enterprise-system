import { getCurrentSession, logoutUser, onSignedOut } from "../services/auth.service.js";
import { getMyProfile } from "../services/profile.service.js";
import { changeUserRole, listUsers } from "../services/admin.service.js";
import { renderUserList } from "../components/user-list.js";
import { ROLE_LABELS } from "../roles.js";
import { showMessage, hideMessage, setLoading } from "../ui.js";
import { initThemeToggle } from "../theme.js";
import { initMotion } from "../motion.js";

const LOGIN_URL = "/index.html";
const DASHBOARD_URL = "/pages/dashboard.html";

const page = document.getElementById("admin-page");
const userList = document.getElementById("user-list");
const logoutButton = document.getElementById("logout-button");

async function endSessionAndLeave() {
  await logoutUser();
  window.location.replace(LOGIN_URL);
}

function showPage() {
  page.hidden = false;
  initMotion();
}

function messageForStatus(status) {
  if (status === 0) {
    return "No se pudo conectar con el servidor. Comprueba que el backend esté encendido.";
  }
  if (status === 400) return "No puedes cambiar tu propio rol.";
  if (status === 403) return "No tienes permiso para administrar usuarios.";
  if (status === 404) return "Ese usuario ya no existe. Recarga la página.";
  return "No se pudo completar la operación. Inténtalo de nuevo.";
}

async function handleSave(user, role) {
  hideMessage();

  // Ask for the session again so the token is always the freshest one.
  const session = await getCurrentSession();
  if (!session) {
    window.location.replace(LOGIN_URL);
    return false;
  }

  const result = await changeUserRole(user.id, role, session.access_token);

  if (result.ok) {
    showMessage("success", `Rol de ${user.full_name} actualizado a ${ROLE_LABELS[role]}.`);
    return true;
  }

  if (result.status === 401) {
    await endSessionAndLeave();
    return false;
  }

  showMessage("error", messageForStatus(result.status));
  return false;
}

async function init() {
  const session = await getCurrentSession();
  if (!session) {
    window.location.replace(LOGIN_URL);
    return;
  }

  const me = await getMyProfile(session.access_token);

  if (!me.ok) {
    if (me.status === 401) {
      await endSessionAndLeave();
      return;
    }
    showMessage("error", messageForStatus(me.status));
    showPage();
    return;
  }

  // Convenience only: the backend refuses non-admins on every admin endpoint anyway.
  if (!me.profile.modules.includes("admin")) {
    window.location.replace(DASHBOARD_URL);
    return;
  }

  const users = await listUsers(session.access_token);

  if (users.ok) {
    renderUserList(userList, users.data, me.profile.id, handleSave);
  } else if (users.status === 401) {
    await endSessionAndLeave();
    return;
  } else {
    showMessage("error", messageForStatus(users.status));
  }

  showPage();
}

logoutButton.addEventListener("click", async () => {
  setLoading(logoutButton, true, "Cerrando...");
  await endSessionAndLeave();
});

// If the session ends in another tab, leave this one too.
onSignedOut(() => window.location.replace(LOGIN_URL));

initThemeToggle();
init();
