import { getCurrentSession, logoutUser, onSignedOut } from "../services/auth.service.js";
import { getMyProfile } from "../services/profile.service.js";
import {
  adjustStock,
  createProduct,
  listProducts,
  updateProduct,
} from "../services/products.service.js";
import { renderProductList } from "../components/product-list.js";
import { showMessage, hideMessage, setLoading } from "../ui.js";
import { initThemeToggle } from "../theme.js";
import { initMotion } from "../motion.js";

const LOGIN_URL = "/index.html";
const DASHBOARD_URL = "/pages/dashboard.html";
const PAGE_SIZE = 10;
const SEARCH_DELAY_MS = 300;

const page = document.getElementById("erp-page");
const list = document.getElementById("product-list");
const searchInput = document.getElementById("search");
const inactiveToggle = document.getElementById("include-inactive");
const newButton = document.getElementById("new-product");
const logoutButton = document.getElementById("logout-button");
const pagination = document.getElementById("pagination");
const pageInfo = document.getElementById("page-info");
const previousButton = document.getElementById("page-previous");
const nextButton = document.getElementById("page-next");

const productPanel = document.getElementById("product-form-panel");
const productForm = document.getElementById("product-form");
const productTitle = document.getElementById("product-form-title");
const productSubmit = document.getElementById("product-submit");
const productCancel = document.getElementById("product-cancel");

const stockPanel = document.getElementById("stock-form-panel");
const stockForm = document.getElementById("stock-form");
const stockTitle = document.getElementById("stock-form-title");
const stockSubmit = document.getElementById("stock-submit");
const stockCancel = document.getElementById("stock-cancel");

const state = {
  search: "",
  includeInactive: false,
  offset: 0,
  total: 0,
  canWrite: false,
  editingId: null,
  adjustingId: null,
};

async function endSessionAndLeave() {
  await logoutUser();
  window.location.replace(LOGIN_URL);
}

function messageForStatus(status) {
  if (status === 0) {
    return "No se pudo conectar con el servidor. Comprueba que el backend esté encendido.";
  }
  if (status === 409) return "Operación rechazada: el código (SKU) ya existe o no hay stock suficiente.";
  if (status === 422) return "Revisa los datos: código, nombre (mínimo 2 letras), precio y cantidades válidos.";
  if (status === 403) return "No tienes permiso para realizar esta acción.";
  if (status === 404) return "Ese producto ya no existe. Se actualizó la lista.";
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

async function loadProducts() {
  const token = await getToken();
  if (!token) return;

  const result = await listProducts(
    {
      search: state.search,
      includeInactive: state.includeInactive,
      limit: PAGE_SIZE,
      offset: state.offset,
    },
    token
  );

  if (result.ok) {
    const { items, total } = result.data;

    if (items.length === 0 && state.offset > 0) {
      state.offset = Math.max(0, state.offset - PAGE_SIZE);
      return loadProducts();
    }

    state.total = total;
    const emptyText = state.search
      ? "Ningún producto coincide con la búsqueda."
      : "Aún no hay productos.";
    renderProductList(list, items, emptyText, state.canWrite, {
      onEdit: openProductForm,
      onAdjust: openStockForm,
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

// ---- product form ----

function closePanels() {
  productPanel.hidden = true;
  stockPanel.hidden = true;
  state.editingId = null;
  state.adjustingId = null;
  productForm.reset();
  stockForm.reset();
}

function openProductForm(product = null) {
  hideMessage();
  closePanels();
  state.editingId = product ? product.id : null;
  productTitle.textContent = product ? "Editar producto" : "Nuevo producto";

  const fields = productForm.elements;
  fields.sku.value = product?.sku ?? "";
  fields.name.value = product?.name ?? "";
  fields.description.value = product?.description ?? "";
  fields.price.value = product?.price ?? "";
  fields.min_stock.value = product?.min_stock ?? 0;
  fields.is_active.checked = product ? product.is_active : true;

  productPanel.hidden = false;
  fields.sku.focus();
}

function readProductForm() {
  const fields = productForm.elements;
  return {
    sku: fields.sku.value.trim(),
    name: fields.name.value.trim(),
    description: fields.description.value.trim(),
    // Kept as text: the backend parses it as an exact decimal.
    price: fields.price.value.trim(),
    min_stock: Number(fields.min_stock.value || 0),
    is_active: fields.is_active.checked,
  };
}

async function handleProductSubmit(event) {
  event.preventDefault();
  hideMessage();

  if (!productForm.reportValidity()) return;

  const token = await getToken();
  if (!token) return;

  const data = readProductForm();
  const isEditing = state.editingId !== null;

  setLoading(productSubmit, true, "Guardando...");
  const result = isEditing
    ? await updateProduct(state.editingId, data, token)
    : await createProduct(data, token);
  setLoading(productSubmit, false);

  if (result.ok) {
    closePanels();
    showMessage(
      "success",
      isEditing ? "Producto actualizado." : "Producto creado. Usa «Ajustar stock» para registrar sus existencias."
    );
    await loadProducts();
    return;
  }

  if (await leaveIfUnauthorized(result)) return;
  showMessage("error", messageForStatus(result.status));
  if (result.status === 404) {
    closePanels();
    await loadProducts();
  }
}

// ---- stock form ----

function openStockForm(product) {
  hideMessage();
  closePanels();
  state.adjustingId = product.id;
  stockTitle.textContent = `Ajustar stock: ${product.name} (actual: ${product.stock})`;
  stockPanel.hidden = false;
  stockForm.elements.delta.focus();
}

async function handleStockSubmit(event) {
  event.preventDefault();
  hideMessage();

  if (!stockForm.reportValidity()) return;

  const token = await getToken();
  if (!token) return;

  const delta = Number(stockForm.elements.delta.value);
  const reason = stockForm.elements.reason.value;

  setLoading(stockSubmit, true, "Guardando...");
  const result = await adjustStock(state.adjustingId, delta, reason, token);
  setLoading(stockSubmit, false);

  if (result.ok) {
    closePanels();
    showMessage("success", `Stock actualizado: ahora hay ${result.data.stock} unidades.`);
    await loadProducts();
    return;
  }

  if (await leaveIfUnauthorized(result)) return;
  showMessage("error", messageForStatus(result.status));
  if (result.status === 404) {
    closePanels();
    await loadProducts();
  }
}

// ---- events ----

let searchTimer;
searchInput.addEventListener("input", () => {
  clearTimeout(searchTimer);
  // Wait until the user stops typing so we do not call the server on every key.
  searchTimer = setTimeout(() => {
    state.search = searchInput.value.trim();
    state.offset = 0;
    loadProducts();
  }, SEARCH_DELAY_MS);
});

inactiveToggle.addEventListener("change", () => {
  state.includeInactive = inactiveToggle.checked;
  state.offset = 0;
  loadProducts();
});

previousButton.addEventListener("click", () => {
  state.offset = Math.max(0, state.offset - PAGE_SIZE);
  loadProducts();
});

nextButton.addEventListener("click", () => {
  state.offset += PAGE_SIZE;
  loadProducts();
});

newButton.addEventListener("click", () => openProductForm());
productCancel.addEventListener("click", closePanels);
stockCancel.addEventListener("click", closePanels);
productForm.addEventListener("submit", handleProductSubmit);
stockForm.addEventListener("submit", handleStockSubmit);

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

  // Convenience only: the backend refuses users without ERP access on every route.
  if (!me.profile.modules.includes("erp")) {
    window.location.replace(DASHBOARD_URL);
    return;
  }

  // The backend also checks this permission on every change; this only hides the buttons.
  state.canWrite = me.profile.permissions.includes("products:write");
  newButton.hidden = !state.canWrite;

  await loadProducts();
  page.hidden = false;
  initMotion();
}

initThemeToggle();
init();
