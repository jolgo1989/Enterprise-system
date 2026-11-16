import { formatMoney } from "../formatters.js";

// The editor for the products of a new order: one line per product, with a live total.
// The total shown here is only an estimate: the server recalculates it from the real prices.
export function createOrderLines(container, totalElement, products) {
  function updateTotal() {
    let total = 0;
    for (const line of container.querySelectorAll(".order-line")) {
      const select = line.querySelector("select");
      const quantity = Number(line.querySelector("input").value);
      const option = select.selectedOptions[0];
      if (option && option.dataset.price && quantity > 0) {
        total += Number(option.dataset.price) * quantity;
      }
    }
    totalElement.textContent = formatMoney(total);
  }

  function addLine() {
    const line = document.createElement("div");
    line.className = "order-line";

    const select = document.createElement("select");
    select.className = "crm-input";
    select.setAttribute("aria-label", "Producto");
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = "Elige un producto";
    select.append(placeholder);

    for (const product of products) {
      const option = document.createElement("option");
      option.value = product.id;
      option.dataset.price = product.price;
      option.disabled = product.stock === 0;
      option.textContent = `${product.sku} · ${product.name} (stock: ${product.stock})`;
      select.append(option);
    }

    const quantity = document.createElement("input");
    quantity.className = "crm-input";
    quantity.type = "number";
    quantity.min = "1";
    quantity.max = "10000";
    quantity.step = "1";
    quantity.value = "1";
    quantity.setAttribute("aria-label", "Cantidad");

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "btn btn-secondary order-line-remove";
    remove.textContent = "Quitar";
    remove.addEventListener("click", () => {
      line.remove();
      updateTotal();
    });

    select.addEventListener("change", updateTotal);
    quantity.addEventListener("input", updateTotal);

    line.append(select, quantity, remove);
    container.append(line);
    updateTotal();
  }

  function reset() {
    container.replaceChildren();
    addLine();
  }

  // Returns [{ product_id, quantity }]. If the same product was picked twice, the quantities
  // are added up (the backend accepts each product only once per order).
  function getItems() {
    const totals = new Map();
    for (const line of container.querySelectorAll(".order-line")) {
      const productId = line.querySelector("select").value;
      const quantity = Number(line.querySelector("input").value);
      if (!productId) continue;
      totals.set(productId, (totals.get(productId) ?? 0) + quantity);
    }
    return [...totals].map(([product_id, quantity]) => ({ product_id, quantity }));
  }

  return { addLine, reset, getItems };
}
