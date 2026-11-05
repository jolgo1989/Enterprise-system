import { formatMoney } from "./order-list.js";

const SVG_NS = "http://www.w3.org/2000/svg";

function createText(tag, className, text) {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = text;
  return element;
}

// "+12 %" / "-5 %" compared with the previous period of the same length.
// Number() is only used here to calculate a display percentage.
function describeChange(current, previous) {
  const before = Number(previous);
  const now = Number(current);
  if (before === 0) {
    return now === 0 ? "Sin cambios" : "Sin datos del periodo anterior";
  }
  const percent = Math.round(((now - before) / before) * 100);
  const sign = percent > 0 ? "+" : "";
  return `${sign}${percent} % frente al periodo anterior`;
}

function createTile(label, value, note, tone) {
  const tile = document.createElement("div");
  tile.className = "kpi-tile";
  if (tone) tile.classList.add(`kpi-${tone}`);
  tile.append(
    createText("span", "kpi-label", label),
    createText("strong", "kpi-value", value),
    createText("span", "kpi-note", note)
  );
  return tile;
}

export function renderKpis(container, kpis, days) {
  const count = new Intl.NumberFormat("es-CO");
  container.replaceChildren(
    createTile(
      "Ventas",
      formatMoney(kpis.revenue),
      describeChange(kpis.revenue, kpis.revenue_previous)
    ),
    createTile(
      "Pedidos",
      count.format(kpis.orders),
      describeChange(kpis.orders, kpis.orders_previous)
    ),
    createTile("Ticket promedio", formatMoney(kpis.average_ticket), "Venta media por pedido"),
    createTile("Unidades vendidas", count.format(kpis.units_sold), `En los últimos ${days} días`),
    createTile(
      "Pedidos cancelados",
      count.format(kpis.cancelled_orders),
      "No cuentan como venta",
      kpis.cancelled_orders > 0 ? "warn" : ""
    ),
    createTile("Clientes nuevos", count.format(kpis.new_customers), `En los últimos ${days} días`),
    createTile(
      "Stock bajo",
      count.format(kpis.low_stock_products),
      "Productos en o bajo su mínimo",
      kpis.low_stock_products > 0 ? "warn" : ""
    ),
    createTile(
      "Valor del inventario",
      formatMoney(kpis.inventory_value),
      "A precio de venta, productos activos"
    )
  );
}

function svg(tag, attributes = {}) {
  const element = document.createElementNS(SVG_NS, tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  return element;
}

function shortDay(isoDay) {
  const [, month, day] = isoDay.split("-");
  return `${day}/${month}`;
}

// A bar chart of the revenue of each day. Built with the DOM (never innerHTML).
// Every bar has a <title>, so hovering shows the exact day, revenue and orders.
export function renderSalesChart(container, salesByDay) {
  const hasSales = salesByDay.some((day) => Number(day.revenue) > 0);
  if (!hasSales) {
    container.replaceChildren(createText("p", "bi-empty", "Aún no hay ventas en este periodo."));
    return;
  }

  const width = 640;
  const height = 220;
  const margin = { top: 8, right: 0, bottom: 1, left: 0 };
  const plotWidth = width - margin.left - margin.right;
  const plotHeight = height - margin.top - margin.bottom;
  const maxRevenue = Math.max(...salesByDay.map((day) => Number(day.revenue)));
  const slot = plotWidth / salesByDay.length;
  const barWidth = Math.max(1, slot * 0.7);

  const chart = svg("svg", {
    viewBox: `0 0 ${width} ${height}`,
    class: "bi-chart",
    role: "img",
    "aria-label": `Ventas por día. Máximo ${formatMoney(maxRevenue)}.`,
  });

  chart.append(
    svg("line", {
      x1: margin.left,
      x2: width - margin.right,
      y1: margin.top + plotHeight,
      y2: margin.top + plotHeight,
      class: "bi-axis",
    })
  );

  salesByDay.forEach((day, index) => {
    const revenue = Number(day.revenue);
    const barHeight = revenue === 0 ? 0 : Math.max(2, (revenue / maxRevenue) * plotHeight);
    const bar = svg("rect", {
      x: margin.left + index * slot + (slot - barWidth) / 2,
      y: margin.top + plotHeight - barHeight,
      width: barWidth,
      height: barHeight,
      rx: Math.min(3, barWidth / 3),
      class: "bi-bar",
    });
    const tooltip = svg("title");
    tooltip.textContent = `${shortDay(day.day)}: ${formatMoney(day.revenue)} · ${day.orders} pedido(s)`;
    bar.append(tooltip);
    chart.append(bar);
  });

  // The axis text is plain HTML (not SVG text) so it keeps a readable size on small screens.
  const caption = createText("p", "bi-chart-caption", `Máx. ${formatMoney(maxRevenue)} por día`);
  const middle = Math.floor((salesByDay.length - 1) / 2);
  const axis = document.createElement("div");
  axis.className = "bi-chart-axis";
  axis.append(
    createText("span", "", shortDay(salesByDay[0].day)),
    createText("span", "", shortDay(salesByDay[middle].day)),
    createText("span", "", shortDay(salesByDay[salesByDay.length - 1].day))
  );

  container.replaceChildren(caption, chart, axis);
}

// A ranking: one row per item with a bar proportional to the first one.
function renderRanking(container, rows, emptyText) {
  if (rows.length === 0) {
    container.replaceChildren(createText("li", "bi-empty", emptyText));
    return;
  }

  const best = Math.max(...rows.map((row) => Number(row.revenue)));
  container.replaceChildren(
    ...rows.map((row) => {
      const item = document.createElement("li");
      item.className = "rank-row";

      const head = document.createElement("div");
      head.className = "rank-head";
            // A row may link somewhere (the customers ranking links to that customer's orders).
      let name = createText("span", "rank-name", row.name);
      if (row.href) {
        name = createText("a", "rank-name rank-link", row.name);
        name.href = row.href;
        name.dataset.pageLink = "";
      }
      head.append(
        name,
        createText("span", "rank-value", formatMoney(row.revenue))
      );


      const track = document.createElement("div");
      track.className = "rank-track";
      const fill = document.createElement("div");
      fill.className = "rank-fill";
      fill.style.width = `${best === 0 ? 0 : Math.max(2, (Number(row.revenue) / best) * 100)}%`;
      track.append(fill);

      item.append(head, track, createText("span", "rank-detail", row.detail));
      return item;
    })
  );
}

export function renderTopProducts(container, products) {
  renderRanking(
    container,
    products.map((product) => ({
      name: product.name,
      revenue: product.revenue,
      detail: `${product.sku} · ${product.units} unidad(es)`,
    })),
    "Aún no hay productos vendidos."
  );
}

export function renderTopCustomers(container, customers) {
  renderRanking(
    container,
    customers.map((customer) => ({
      name: customer.full_name,
      revenue: customer.revenue,
      detail: `${customer.orders} pedido(s)`,
      href: `/pages/orders.html?customer=${encodeURIComponent(customer.customer_id)}`,
    })),
    "Aún no hay clientes con compras."
  );
}

export function renderLowStock(container, products) {
  if (products.length === 0) {
    container.replaceChildren(createText("li", "bi-empty", "Todo el inventario está por encima de su mínimo."));
    return;
  }

  container.replaceChildren(
    ...products.map((product) => {
      const item = document.createElement("li");
      item.className = "stock-row";
      const out = product.stock === 0;
      const badge = createText("span", "stock-badge", out ? "Agotado" : `${product.stock} en stock`);
      if (out) badge.classList.add("stock-out");
      item.append(
        createText("span", "rank-name", `${product.name} (${product.sku})`),
        createText("span", "rank-detail", `Mínimo: ${product.min_stock}`),
        badge
      );
      return item;
    })
  );
}
