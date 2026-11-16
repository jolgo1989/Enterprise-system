const count = new Intl.NumberFormat("es-CO");
const money = new Intl.NumberFormat("es-CO", {
  style: "currency",
  currency: "COP",
  maximumFractionDigits: 2,
});

export const formatCount = (value) => count.format(value);

// Amounts arrive as text ("68001.00"); Number() is only used to format them for display.
export const formatMoney = (value) => money.format(Number(value));

export const formatDate = (isoDate) =>
  new Date(isoDate).toLocaleString("es-CO", { dateStyle: "medium", timeStyle: "short" });
