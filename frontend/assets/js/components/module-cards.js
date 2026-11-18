import { createText } from "../dom.js";

const MODULES = [
  { key: "crm", title: "CRM", description: "Clientes y relaciones comerciales" },
  { key: "erp", title: "ERP", description: "Productos, inventario y ventas" },
  { key: "bi", title: "BI", description: "Indicadores para decidir mejor" },
  { key: "admin", title: "Administración", description: "Usuarios y roles" },
];

function createCard(module, isAllowed, onOpen) {
  const card = document.createElement("button");
  card.type = "button";
  card.className = "module-card";
  card.disabled = !isAllowed;
  card.dataset.module = module.key;

  card.append(
    createText("span", "module-card-title", module.title),
    createText("span", "module-card-description", module.description),
    createText("span", "module-card-state", isAllowed ? "Abrir" : "Sin acceso"),
  );

  if (isAllowed) {
    card.addEventListener("click", () => onOpen(module));
  }

  return card;
}

// Draws one card per module. Cards for modules the user cannot use are disabled.
// This only affects what is shown: the backend enforces the real permissions.
export function renderModuleCards(container, allowedKeys, onOpen) {
  container.replaceChildren(
    ...MODULES.map((module) => createCard(module, allowedKeys.includes(module.key), onOpen)),
  );
}
