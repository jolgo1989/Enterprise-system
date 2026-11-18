import { createText } from "../dom.js";
import { formatCount, formatMoney } from "../formatters.js";

function createTile({ label, value, note, href, warn }) {
  const tile = document.createElement("a");
  tile.className = "summary-tile";
  if (warn) tile.classList.add("summary-warn");
  tile.href = href;
  tile.dataset.pageLink = "";

  for (const [tag, className, text] of [
    ["span", "summary-label", label],
    ["strong", "summary-value", value],
    ["span", "summary-note", note],
  ]) {
    tile.append(createText(tag, className, text));
  }
  return tile;
}

// Builds one clickable tile per number the backend sent. A module the user cannot use has no
// block in the answer, so it simply has no tiles. Everything is built with textContent.
export function renderDashboardSummary(container, summary) {
  const tiles = [];

  if (summary.crm) {
    tiles.push({
      label: "Clientes",
      value: formatCount(summary.crm.customers),
      note: "Registrados en el CRM",
      href: "/pages/crm.html",
    });
  }

  if (summary.erp) {
    tiles.push(
      {
        label: "Productos activos",
        value: formatCount(summary.erp.active_products),
        note: "En el catálogo",
        href: "/pages/erp.html",
      },
      {
        label: "Stock bajo",
        value: formatCount(summary.erp.low_stock_products),
        note: "En o bajo su mínimo",
        href: "/pages/erp.html",
        warn: summary.erp.low_stock_products > 0,
      },
      {
        label: "Pedidos de hoy",
        value: formatCount(summary.erp.orders_today),
        note: "Completados",
        href: "/pages/orders.html",
      },
    );
  }

  if (summary.bi) {
    // Amounts arrive as text ("68001.00"); formatMoney parses them for display.
    tiles.push(
      {
        label: "Ventas de hoy",
        value: formatMoney(summary.bi.revenue_today),
        note: "Pedidos completados",
        href: "/pages/bi.html",
      },
      {
        label: "Ventas de 7 días",
        value: formatMoney(summary.bi.revenue_week),
        note: "Incluye hoy",
        href: "/pages/bi.html",
      },
    );
  }

  container.replaceChildren(...tiles.map(createTile));
  container.hidden = tiles.length === 0;
}
