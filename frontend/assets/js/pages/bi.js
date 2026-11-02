import { getCurrentSession, logoutUser, onSignedOut } from "../services/auth.service.js";
import { getMyProfile } from "../services/profile.service.js";
import { getOverview } from "../services/bi.service.js";
import {
  renderKpis,
  renderLowStock,
  renderSalesChart,
  renderTopCustomers,
  renderTopProducts,
} from "../components/bi-charts.js";
import { showMessage, hideMessage, setLoading } from "../ui.js";
import { initThemeToggle } from "../theme.js";
import { initMotion } from "../motion.js";

const LOGIN_URL = "/index.html";
const DASHBOARD_URL = "/pages/dashboard.html";
const DEFAULT_DAYS = 30;

const page = document.getElementById("bi-page");
const periodSelect = document.getElementById("period");
const refreshButton = document.getElementById("refresh");
const logoutButton = document.getElementById("logout-button");
const content = document.getElementById("bi-content");
const rangeLabel = document.getElementById("range-label");
const kpis = document.getElementById("kpis");
const salesChart = document.getElementById("sales-chart");
const topProducts = document.getElementById("top-products");
const topCustomers = document.getElementById("top-customers");
const lowStock = document.getElementById("low-stock");

async function endSessionAndLeave() {
  await logoutUser();
  window.location.replace(LOGIN_URL);
}

function messageForStatus(status) {
  switch (status) {
    case 0:
      return "No se pudo conectar con el servidor. Comprueba que el backend esté encendido.";
    case 403:
      return "No tienes acceso al módulo BI.";
    case 422:
      return "El periodo elegido no es válido.";
    default:
      return "No se pudieron cargar los indicadores. Inténtalo de nuevo.";
  }
}

function formatRange(period) {
  const format = (isoDay) => {
    const [year, month, day] = isoDay.split("-").map(Number);
    return new Date(year, month - 1, day).toLocaleDateString("es-CO", { dateStyle: "medium" });
  };
  return `${format(period.start)} – ${format(period.end)}`;
}

async function loadOverview() {
  hideMessage();

  const session = await getCurrentSession();
  if (!session) {
    window.location.replace(LOGIN_URL);
    return;
  }

  const days = Number(periodSelect.value);
  setLoading(refreshButton, true, "Actualizando...");
  const result = await getOverview(days, session.access_token);
  setLoading(refreshButton, false);

  if (!result.ok) {
    if (result.status === 401) {
      await endSessionAndLeave();
      return;
    }
    showMessage("error", messageForStatus(result.status));
    return;
  }

  const data = result.data;
  rangeLabel.textContent = formatRange(data.period);
  renderKpis(kpis, data.kpis, data.period.days);
  renderSalesChart(salesChart, data.sales_by_day);
  renderTopProducts(topProducts, data.top_products);
  renderTopCustomers(topCustomers, data.top_customers);
  renderLowStock(lowStock, data.low_stock);
  content.hidden = false;
}

periodSelect.addEventListener("change", loadOverview);
refreshButton.addEventListener("click", loadOverview);

logoutButton.addEventListener("click", async () => {
  setLoading(logoutButton, true, "Cerrando...");
  await endSessionAndLeave();
});

// If the session ends in another tab, leave this one too.
onSignedOut(() => window.location.replace(LOGIN_URL));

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
    page.hidden = false;
    initMotion();
    return;
  }

  // Convenience only: the backend refuses users without the BI module on every request.
  if (!me.profile.modules.includes("bi")) {
    window.location.replace(DASHBOARD_URL);
    return;
  }

  periodSelect.value = String(DEFAULT_DAYS);
  await loadOverview();
  page.hidden = false;
  initMotion();
}

initThemeToggle();
init();
