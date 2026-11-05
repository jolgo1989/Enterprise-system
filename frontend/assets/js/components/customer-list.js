function createText(tag, className, text) {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = text;
  return element;
}

function createActionButton(label, className, onClick) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = `btn btn-secondary ${className}`;
  button.textContent = label;
  button.addEventListener("click", onClick);
  return button;
}

function createRow(customer, { onEdit, onDelete, onOrders }) {
  const row = document.createElement("li");
  row.className = "customer-row";

  const info = document.createElement("div");
  info.className = "customer-info";
  info.append(createText("span", "customer-name", customer.full_name));

  const contact = [customer.email, customer.phone].filter(Boolean).join(" · ");
  if (contact) info.append(createText("span", "customer-detail", contact));
  if (customer.company) info.append(createText("span", "customer-detail", customer.company));

  const actions = document.createElement("div");
  actions.className = "customer-actions";
    // "Pedidos" only exists if the page passes the handler (users with the ERP module).
  if (onOrders) {
    actions.append(createActionButton("Pedidos", "customer-orders", () => onOrders(customer)));
  }
  actions.append(
    createActionButton("Editar", "customer-edit", () => onEdit(customer)),
    createActionButton("Eliminar", "customer-delete", () => onDelete(customer))
  );
  row.append(info, actions);
  return row;
}

// Draws one row per customer, or an explanation when there is nothing to show.
// Everything is built with textContent, so customer data can never inject HTML.
export function renderCustomerList(container, customers, emptyText, handlers) {
  if (customers.length === 0) {
    container.replaceChildren(createText("li", "customer-empty", emptyText));
    return;
  }

  container.replaceChildren(...customers.map((customer) => createRow(customer, handlers)));
}
