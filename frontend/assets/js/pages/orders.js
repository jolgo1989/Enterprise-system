import { getCurrentSession, logoutUser, onSignedOut } from "../services/auth.service.js";
import { getMyProfile } from "../services/profile.service.js";
import { getCustomer, listCustomers } from "../services/customers.service.js";
import { listProducts } from "../services/products.service.js";
import { cancelOrder, createOrder, getOrder, listOrders } from "../services/orders.service.js";
import {
  createStatusBadge,
  formatDate,
  formatMoney,
  renderOrderList,
} from "../components/order-list.js";
import { createOrderLines } from "../components/order-lines.js";
import { showMessage, hideMessage, setLoading } from "../ui.js";
import { initThemeToggle } from "../theme.js";
import { initMotion } from "../motion.js";

const LOGIN_URL = "/index.html";
const DASHBOARD_URL = "/pages/dashboard.html";
const PAGE_SIZE = 10;
const PICKER_SIZE = 100;
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

const page = document.getElementById("orders-page");
const list = document.getElementById("order-list");
const statusFilter = document.getElementById("status-filter");
const newButton = document.getElementById("new-order");
const logoutButton = document.getElementById("logout-button");
const customerFilter = document.getElementById("customer-filter");
const customerFilterName = document.getElementById("customer-filter-name");
const clearCustomerFilter = document.getElementById("clear-customer-filter");
const pagination = document.getElementById("pagination");
const pageInfo = document.getElementById("page-info");
const previousButton = document.getElementById("page-previous");
const nextButton = document.getElementById("page-next");

const formPanel = document.getElementById("order-form-panel");
const form = document.getElementById("order-form");
const customerSelect = document.getElementById("order-customer");
const notesInput = document.getElementById("order-notes");
const linesContainer = document.getElementById("order-lines");
const addLineButton = document.getElementById("add-line");
const totalElement = document.getElementById("order-total");
const submitButton = document.getElementById("order-submit");
const cancelFormButton = document.getElementById("order-cancel-form");

const detailPanel = document.getElementById("order-detail-panel");
const detailTitle = document.getElementById("detail-title");
const detailMeta = document.getElementById("detail-meta");
const detailItems = document.getElementById("detail-items");
const detailTotal = document.getElementById("detail-total");
const detailNotes = document.getElementById("detail-notes");
const cancelOrderButton = document.getElementById("cancel-order");
const closeDetailButton = document.getElementById("close-detail");

// "?customer=<id>" (from the CRM or the BI page) shows only the orders of that customer.
// It is only a filter: the id is checked here and again by the backend.
function readCustomerFromUrl() {
  const value = new URLSearchParams(window.location.search).get("customer");
  return value && UUID_PATTERN.test(value) ? value : "";
}

const state = {
  customerId: readCustomerFromUrl(),
  customerName: "",
  modules: [],
  status: "",
  offset: 0,
  total: 0,
  canCreate: false,
  canCancel: false,
  viewingId: null,
  lines: null,
};

async function endSessionAndLeave() {
  await logoutUser();
  window.location.replace(LOGIN_URL);
}

// The stock and availability rules come from the server; the SKU is the part after ": ".
function skuFrom(detail) {
  return detail && detail.includes(": ") ? detail.split(": ")[1] : null;
}

function messageForError(result) {
  const sku = skuFrom(result.detail);
  switch (result.status) {
    case 0:
      return "No se pudo conectar con el servidor. Comprueba que el backend esté encendido.";
    case 409:
      if (result.detail?.startsWith("Not enough stock")) {
        return `No hay stock suficiente${sku ? ` de ${sku}` : ""}. No se creó el pedido ni se descontó nada.`;
      }
      if (result.detail?.startsWith("Product is not available")) {
        return `El producto${sku ? ` ${sku}` : ""} está inactivo y no se puede vender.`;
      }
      if (result.detail?.includes("already cancelled")) return "Ese pedido ya estaba cancelado.";
      return "La operación fue rechazada. Recarga la página e inténtalo de nuevo.";
    case 422:
      return "Revisa el pedido: elige un cliente y al menos un producto con cantidad válida.";
    case 403:
      return "No tienes permiso para realizar esta acción.";
    case 404:
      return "Ese pedido ya no existe. Se actualizó la lista.";
    default:
      return "No se pudo completar la operación. Inténtalo de nuevo.";
  }
}

// Returns a fresh access token, or sends the user to the login page.
async function getToken() {
  const session = await getCurrentSession();
  if (!session) {
    window.location.replace(LOGIN_URL);
    return null;
  }
  return session.access_token;
}

// Handles errors shared by every call. Returns true if the page is being left.
async function leaveIfUnauthorized(result) {
  if (result.status === 401) {
    await endSessionAndLeave();
    return true;
  }
  return false;
}

// ---- list ----

async function loadOrders() {
  const token = await getToken();
  if (!token) return;

  const result = await listOrders(
    { status: state.status, customerId: state.customerId, limit: PAGE_SIZE, offset: state.offset },
    token
  );

  if (result.ok) {
    const { items, total } = result.data;

    if (items.length === 0 && state.offset > 0) {
      state.offset = Math.max(0, state.offset - PAGE_SIZE);
      return loadOrders();
    }

    state.total = total;
    const emptyText = state.customerId
      ? "Este cliente aún no tiene pedidos."
      : "Aún no hay pedidos.";
    renderOrderList(list, items, emptyText, openDetail);
    renderPagination(items.length);
    return;
  }

  if (await leaveIfUnauthorized(result)) return;
  showMessage("error", messageForError(result));
}

function renderPagination(shown) {
  pagination.hidden = state.total <= PAGE_SIZE;
  const from = state.total === 0 ? 0 : state.offset + 1;
  pageInfo.textContent = `${from}–${state.offset + shown} de ${state.total}`;
  previousButton.disabled = state.offset === 0;
  nextButton.disabled = state.offset + PAGE_SIZE >= state.total;
}

// ---- new order ----

function closePanels() {
  formPanel.hidden = true;
  detailPanel.hidden = true;
  state.viewingId = null;
  form.reset();
}

async function openNewOrder() {
  hideMessage();
  closePanels();

  const token = await getToken();
  if (!token) return;

  // Fresh customers and products every time, so stock and prices are current.
  const [customers, products] = await Promise.all([
    listCustomers({ limit: PICKER_SIZE, offset: 0 }, token),
    listProducts({ limit: PICKER_SIZE, offset: 0 }, token),
  ]);

  for (const result of [customers, products]) {
    if (!result.ok) {
      if (await leaveIfUnauthorized(result)) return;
      showMessage("error", messageForError(result));
      return;
    }
  }

  if (customers.data.items.length === 0) {
    showMessage("error", "Primero crea un cliente en el módulo CRM.");
    return;
  }
  if (products.data.items.length === 0) {
    showMessage("error", "Primero crea productos y registra su stock.");
    return;
  }

  // The picker only holds the first customers; if we came from a customer's page, make sure
  // that customer is in it.
  let preselected = state.customerId;
  if (preselected && !customers.data.items.some((customer) => customer.id === preselected)) {
    const extra = await getCustomer(preselected, token);
    if (extra.ok) customers.data.items.unshift(extra.data);
    else preselected = "";
  }

  const options = customers.data.items.map((customer) => {
    const option = document.createElement("option");
    option.value = customer.id;
    option.textContent = customer.email
      ? `${customer.full_name} (${customer.email})`
      : customer.full_name;
    return option;
  });
  const placeholder = document.createElement("option");
  placeholder.value = "";
  placeholder.textContent = "Elige un cliente";
  customerSelect.replaceChildren(placeholder, ...options);
  if (preselected) customerSelect.value = preselected;

  state.lines = createOrderLines(linesContainer, totalElement, products.data.items);
  state.lines.reset();

  formPanel.hidden = false;
  (preselected ? linesContainer.querySelector("select") : customerSelect).focus();
}

async function handleSubmit(event) {
  event.preventDefault();
  hideMessage();

  const items = state.lines ? state.lines.getItems() : [];
  if (!customerSelect.value || items.length === 0) {
    showMessage("error", "Elige un cliente y al menos un producto.");
    return;
  }

  const token = await getToken();
  if (!token) return;

  setLoading(submitButton, true, "Creando...");
  const result = await createOrder(
    { customerId: customerSelect.value, notes: notesInput.value.trim(), items },
    token
  );
  setLoading(submitButton, false);

  if (result.ok) {
    closePanels();
    showMessage(
      "success",
      `Pedido creado por ${formatMoney(result.data.total)}. El stock ya se descontó.`
    );
    state.offset = 0;
    await loadOrders();
    return;
  }

  if (await leaveIfUnauthorized(result)) return;
  showMessage("error", messageForError(result));
}

// ---- detail and cancel ----

function createText(tag, className, text) {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = text;
  return element;
}

function renderDetail(order) {
  state.viewingId = order.id;
  detailTitle.textContent = `Pedido de ${order.customer.full_name}`;

  detailMeta.replaceChildren(
    createStatusBadge(order.status),
    createText("span", "order-detail", formatDate(order.created_at))
  );
  if (order.cancelled_at) {
    detailMeta.append(
      createText("span", "order-detail", `Cancelado el ${formatDate(order.cancelled_at)}`)
    );
  }

  detailItems.replaceChildren(
    ...order.items.map((item) => {
      const row = document.createElement("li");
      row.className = "detail-item";
      row.append(
        createText("span", "detail-item-name", `${item.quantity} × ${item.product_name} (${item.sku})`),
        createText(
          "span",
          "detail-item-price",
          `${formatMoney(item.unit_price)} c/u · ${formatMoney(item.line_total)}`
        )
      );
      return row;
    })
  );

  detailTotal.textContent = formatMoney(order.total);
  detailNotes.textContent = order.notes ? `Notas: ${order.notes}` : "";
  detailNotes.hidden = !order.notes;
  cancelOrderButton.hidden = !(state.canCancel && order.status === "completed");

  formPanel.hidden = true;
  detailPanel.hidden = false;
}

async function openDetail(summary) {
  hideMessage();

  const token = await getToken();
  if (!token) return;

  const result = await getOrder(summary.id, token);

  if (result.ok) {
    renderDetail(result.data);
    return;
  }

  if (await leaveIfUnauthorized(result)) return;
  showMessage("error", messageForError(result));
  if (result.status === 404) await loadOrders();
}

async function handleCancelOrder() {
  hideMessage();

  if (
    !window.confirm("¿Cancelar este pedido? Las unidades volverán al inventario y no se puede deshacer.")
  ) {
    return;
  }

  const token = await getToken();
  if (!token) return;

  setLoading(cancelOrderButton, true, "Cancelando...");
  const result = await cancelOrder(state.viewingId, token);
  setLoading(cancelOrderButton, false);

  if (result.ok) {
    renderDetail(result.data);
    showMessage("success", "Pedido cancelado. Las unidades volvieron al inventario.");
    await loadOrders();
    return;
  }

  if (await leaveIfUnauthorized(result)) return;
  showMessage("error", messageForError(result));
  if (result.status === 404 || result.status === 409) {
    closePanels();
    await loadOrders();
  }
}

// ---- customer filter ----

async function showCustomerFilter(token) {
  if (!state.customerId) {
    customerFilter.hidden = true;
    return;
  }

  // Only users with the CRM module can read a customer; the others see a generic text.
  state.customerName = "";
  if (state.modules.includes("crm")) {
    const customer = await getCustomer(state.customerId, token);
    if (customer.ok) state.customerName = customer.data.full_name;
  }

  customerFilterName.textContent = state.customerName
    ? `Mostrando los pedidos de ${state.customerName}`
    : "Mostrando los pedidos de un cliente";
  customerFilter.hidden = false;
}

clearCustomerFilter.addEventListener("click", () => {
  state.customerId = "";
  state.offset = 0;
  customerFilter.hidden = true;
  window.history.replaceState(null, "", window.location.pathname);
  loadOrders();
});

// ---- events ----

statusFilter.addEventListener("change", () => {
  state.status = statusFilter.value;
  state.offset = 0;
  loadOrders();
});

previousButton.addEventListener("click", () => {
  state.offset = Math.max(0, state.offset - PAGE_SIZE);
  loadOrders();
});

nextButton.addEventListener("click", () => {
  state.offset += PAGE_SIZE;
  loadOrders();
});

newButton.addEventListener("click", openNewOrder);
addLineButton.addEventListener("click", () => state.lines?.addLine());
cancelFormButton.addEventListener("click", closePanels);
closeDetailButton.addEventListener("click", closePanels);
cancelOrderButton.addEventListener("click", handleCancelOrder);
form.addEventListener("submit", handleSubmit);

logoutButton.addEventListener("click", async () => {
  setLoading(logoutButton, true, "Cerrando...");
  await endSessionAndLeave();
});

// If the session ends in another tab, leave this one too.
onSignedOut(() => window.location.replace(LOGIN_URL));

// ---- start ----

async function init() {
  const token = await getToken();
  if (!token) return;

  const me = await getMyProfile(token);

  if (!me.ok) {
    if (await leaveIfUnauthorized(me)) return;
    showMessage("error", messageForError(me));
    page.hidden = false;
    initMotion();
    return;
  }

  // Convenience only: the backend refuses users without ERP access on every route.
  if (!me.profile.modules.includes("erp")) {
    window.location.replace(DASHBOARD_URL);
    return;
  }

  // The backend also checks these permissions; this only hides the buttons.
  state.modules = me.profile.modules;
  state.canCreate = me.profile.permissions.includes("orders:create");
  state.canCancel = me.profile.permissions.includes("orders:cancel");
  newButton.hidden = !state.canCreate;

  await showCustomerFilter(token);
  await loadOrders();
  page.hidden = false;
  initMotion();
}

initThemeToggle();
init();
