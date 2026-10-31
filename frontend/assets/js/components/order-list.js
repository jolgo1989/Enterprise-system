const money = new Intl.NumberFormat("es-CO", {
  style: "currency",
  currency: "COP",
  maximumFractionDigits: 2,
});

export function formatMoney(value) {
  // Amounts arrive as text ("68001.00"); Number() is only used to format them for display.
  return money.format(Number(value));
}

export function formatDate(isoDate) {
  return new Date(isoDate).toLocaleString("es-CO", { dateStyle: "medium", timeStyle: "short" });
}

function createText(tag, className, text) {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = text;
  return element;
}

export function createStatusBadge(status) {
  const badge = createText(
    "span",
    "status-badge",
    status === "cancelled" ? "Cancelado" : "Completado"
  );
  if (status === "cancelled") badge.classList.add("status-cancelled");
  return badge;
}

function createRow(order, onView) {
  const row = document.createElement("li");
  row.className = "order-row";

  const info = document.createElement("div");
  info.className = "order-info";
  info.append(
    createText("span", "order-customer", order.customer_name),
    createText("span", "order-detail", `${formatMoney(order.total)} · ${formatDate(order.created_at)}`)
  );

  const side = document.createElement("div");
  side.className = "order-side";

  const view = document.createElement("button");
  view.type = "button";
  view.className = "btn btn-secondary order-view";
  view.textContent = "Ver";
  view.addEventListener("click", () => onView(order));

  side.append(createStatusBadge(order.status), view);
  row.append(info, side);
  return row;
}

// Draws one row per order, or an explanation when there is nothing to show.
// Everything is built with textContent, so order data can never inject HTML.
export function renderOrderList(container, orders, emptyText, onView) {
  if (orders.length === 0) {
    container.replaceChildren(createText("li", "customer-empty", emptyText));
    return;
  }

  container.replaceChildren(...orders.map((order) => createRow(order, onView)));
}
