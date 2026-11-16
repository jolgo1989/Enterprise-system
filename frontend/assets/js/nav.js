import { getCurrentSession } from "./services/auth.service.js";
import { getMyProfile } from "./services/profile.service.js";

// One navigation bar for every page. Each link is shown only if the user's role has that module.
// This is a convenience: the backend still checks the permissions on every request.
const LINKS = [
  { href: "/pages/dashboard.html", label: "Panel", module: null },
  { href: "/pages/crm.html", label: "Clientes", module: "crm" },
  { href: "/pages/erp.html", label: "Productos", module: "erp" },
  { href: "/pages/orders.html", label: "Pedidos", module: "erp" },
  { href: "/pages/bi.html", label: "Indicadores", module: "bi" },
  { href: "/pages/admin.html", label: "Usuarios", module: "admin" },
];

function createLink(link) {
  const anchor = document.createElement("a");
  anchor.className = "btn btn-secondary app-nav-link";
  anchor.href = link.href;
  anchor.textContent = link.label;
  anchor.dataset.pageLink = "";
  if (window.location.pathname === link.href) anchor.setAttribute("aria-current", "page");
  return anchor;
}

async function initNav() {
  const container = document.getElementById("app-nav");
  if (!container) return;

  const session = await getCurrentSession();
  if (!session) return;

  const me = await getMyProfile(session.access_token);
  if (!me.ok) return; // each page already explains its own errors

  const allowed = LINKS.filter(
    ({ module }) => !module || me.profile.modules.includes(module)
  );
  container.replaceChildren(...allowed.map((link) => createLink(link)));
}

void initNav();
