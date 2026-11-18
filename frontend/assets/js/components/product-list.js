import { createActionButton, createText } from "../dom.js";
import { formatMoney } from "../formatters.js";

function createStockBadge(product) {
  const isOut = product.stock === 0;
  const isLow = !isOut && product.stock <= product.min_stock;

  const badge = createText("span", "stock-badge", `Stock: ${product.stock}`);
  if (isOut) {
    badge.classList.add("stock-out");
    badge.textContent = "Agotado";
  } else if (isLow) {
    badge.classList.add("stock-low");
    badge.textContent = `Stock bajo: ${product.stock}`;
  }
  return badge;
}

function createRow(product, canWrite, { onEdit, onAdjust }) {
  const row = document.createElement("li");
  row.className = "product-row";
  if (!product.is_active) row.classList.add("product-inactive");

  const info = document.createElement("div");
  info.className = "product-info";

  const title = createText("span", "product-name", product.name);
  info.append(title);
  // Price arrives as text ("25000.50"); formatMoney parses it for display.
  info.append(
    createText("span", "product-detail", `${product.sku} · ${formatMoney(product.price)}`),
  );
  if (!product.is_active) info.append(createText("span", "product-detail", "Inactivo"));

  const side = document.createElement("div");
  side.className = "product-side";
  side.append(createStockBadge(product));

  if (canWrite) {
    const actions = document.createElement("div");
    actions.className = "customer-actions";
    actions.append(
      createActionButton("Ajustar stock", "product-adjust", () => onAdjust(product)),
      createActionButton("Editar", "product-edit", () => onEdit(product)),
    );
    side.append(actions);
  }

  row.append(info, side);
  return row;
}

// Draws one row per product. Sellers (no write permission) get no action buttons:
// that only hides them, since the backend refuses their requests anyway.
export function renderProductList(container, products, emptyText, canWrite, handlers) {
  if (products.length === 0) {
    container.replaceChildren(createText("li", "customer-empty", emptyText));
    return;
  }

  container.replaceChildren(...products.map((product) => createRow(product, canWrite, handlers)));
}
