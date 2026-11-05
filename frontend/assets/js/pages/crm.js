import { getCurrentSession, logoutUser, onSignedOut } from "../services/auth.service.js";
import { getMyProfile } from "../services/profile.service.js";
import {
  createCustomer,
  deleteCustomer,
  listCustomers,
  updateCustomer,
} from "../services/customers.service.js";
import { renderCustomerList } from "../components/customer-list.js";
import { showMessage, hideMessage, setLoading } from "../ui.js";
import { initThemeToggle } from "../theme.js";
import { initMotion } from "../motion.js";

const LOGIN_URL = "/index.html";
const DASHBOARD_URL = "/pages/dashboard.html";
const PAGE_SIZE = 10;
const SEARCH_DELAY_MS = 300;

const page = document.getElementById("crm-page");
const list = document.getElementById("customer-list");
const searchInput = document.getElementById("search");
const newButton = document.getElementById("new-customer");
const logoutButton = document.getElementById("logout-button");
const pagination = document.getElementById("pagination");
const pageInfo = document.getElementById("page-info");
const previousButton = document.getElementById("page-previous");
const nextButton = document.getElementById("page-next");

const formPanel = document.getElementById("customer-form-panel");
const form = document.getElementById("customer-form");
const formTitle = document.getElementById("form-title");
const submitButton = document.getElementById("form-submit");
const cancelButton = document.getElementById("form-cancel");

const state = { search: "", offset: 0, total: 0, editingId: null, canSeeOrders: false };

async function endSessionAndLeave() {
  await logoutUser();
  window.location.replace(LOGIN_URL);
}

function messageForStatus(status) {
  if (status === 0) {
    return "No se pudo conectar con el servidor. Comprueba que el backend esté encendido.";
  }
  if (status === 409) return "Ya existe un cliente con ese correo.";
  if (status === 422) return "Revisa los datos: nombre (mínimo 2 letras), correo y teléfono válidos.";
  if (status === 403) return "No tienes acceso al módulo de clientes.";
  if (status === 404) return "Ese cliente ya no existe. Se actualizó la lista.";
  return "No se pudo completar la operación. Inténtalo de nuevo.";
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

async function loadCustomers() {
  const token = await getToken();
  if (!token) return;

  const result = await listCustomers(
    { search: state.search, limit: PAGE_SIZE, offset: state.offset },
    token
  );

  if (result.ok) {
    const { items, total } = result.data;

    // The last customer of a page was deleted: go back one page.
    if (items.length === 0 && state.offset > 0) {
      state.offset = Math.max(0, state.offset - PAGE_SIZE);
      return loadCustomers();
    }

    state.total = total;
    const emptyText = state.search ? "Ningún cliente coincide con la búsqueda." : "Aún no hay clientes. Crea el primero.";
       renderCustomerList(list, items, emptyText, {
      onEdit: openForm,
      onDelete: handleDelete,
      // Only users with the ERP module get the "Pedidos" button (the backend checks it too).
      onOrders: state.canSeeOrders ? openOrders : undefined,
    });
    renderPagination(items.length);
    return;
  }

  if (await leaveIfUnauthorized(result)) return;
  showMessage("error", messageForStatus(result.status));
}

function renderPagination(shown) {
  pagination.hidden = state.total <= PAGE_SIZE;
  const from = state.total === 0 ? 0 : state.offset + 1;
  pageInfo.textContent = `${from}–${state.offset + shown} de ${state.total}`;
  previousButton.disabled = state.offset === 0;
  nextButton.disabled = state.offset + PAGE_SIZE >= state.total;
}

// ---- orders of a customer ----

function openOrders(customer) {
  window.location.assign(`/pages/orders.html?customer=${encodeURIComponent(customer.id)}`);
}


// ---- form ----

function openForm(customer = null) {
  hideMessage();
  state.editingId = customer ? customer.id : null;
  formTitle.textContent = customer ? "Editar cliente" : "Nuevo cliente";

  form.elements.full_name.value = customer?.full_name ?? "";
  form.elements.email.value = customer?.email ?? "";
  form.elements.phone.value = customer?.phone ?? "";
  form.elements.company.value = customer?.company ?? "";
  form.elements.notes.value = customer?.notes ?? "";

  formPanel.hidden = false;
  form.elements.full_name.focus();
}

function closeForm() {
  formPanel.hidden = true;
  state.editingId = null;
  form.reset();
}

function readForm() {
  const value = (name) => form.elements[name].value.trim();
  // Blank optional fields are sent as "" and the backend stores them as empty (null).
  return {
    full_name: value("full_name"),
    email: value("email"),
    phone: value("phone"),
    company: value("company"),
    notes: value("notes"),
  };
}

async function handleSubmit(event) {
  event.preventDefault();
  hideMessage();

  if (!form.reportValidity()) return;

  const token = await getToken();
  if (!token) return;

  const data = readForm();
  const isEditing = state.editingId !== null;

  setLoading(submitButton, true, "Guardando...");
  const result = isEditing
    ? await updateCustomer(state.editingId, data, token)
    : await createCustomer(data, token);
  setLoading(submitButton, false);

  if (result.ok) {
    closeForm();
    showMessage("success", isEditing ? "Cliente actualizado." : "Cliente creado.");
    await loadCustomers();
    return;
  }

  if (await leaveIfUnauthorized(result)) return;
  showMessage("error", messageForStatus(result.status));
  if (result.status === 404) {
    closeForm();
    await loadCustomers();
  }
}

// ---- delete ----

async function handleDelete(customer) {
  hideMessage();

  if (!window.confirm(`¿Eliminar a ${customer.full_name}? Esta acción no se puede deshacer.`)) {
    return;
  }

  const token = await getToken();
  if (!token) return;

  const result = await deleteCustomer(customer.id, token);

  if (result.ok) {
    showMessage("success", "Cliente eliminado.");
    await loadCustomers();
    return;
  }

  if (await leaveIfUnauthorized(result)) return;
  if (result.status === 409) {
    showMessage("error", "No se puede eliminar: el cliente tiene pedidos registrados.");
    return;
  }
  showMessage("error", messageForStatus(result.status));
  if (result.status === 404) await loadCustomers();
}

// ---- events ----

let searchTimer;
searchInput.addEventListener("input", () => {
  clearTimeout(searchTimer);
  // Wait until the user stops typing so we do not call the server on every key.
  searchTimer = setTimeout(() => {
    state.search = searchInput.value.trim();
    state.offset = 0;
    loadCustomers();
  }, SEARCH_DELAY_MS);
});

previousButton.addEventListener("click", () => {
  state.offset = Math.max(0, state.offset - PAGE_SIZE);
  loadCustomers();
});

nextButton.addEventListener("click", () => {
  state.offset += PAGE_SIZE;
  loadCustomers();
});

newButton.addEventListener("click", () => openForm());
cancelButton.addEventListener("click", closeForm);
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
    showMessage("error", messageForStatus(me.status));
    page.hidden = false;
    initMotion();
    return;
  }

  // Convenience only: the backend refuses users without CRM access on every route.
  if (!me.profile.modules.includes("crm")) {
    window.location.replace(DASHBOARD_URL);
    return;
  }

  state.canSeeOrders = me.profile.modules.includes("erp");

  await loadCustomers();
  page.hidden = false;
  initMotion();
}

initThemeToggle();
init();
