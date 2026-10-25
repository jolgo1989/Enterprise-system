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

  const title = document.createElement("span");
  title.className = "module-card-title";
  title.textContent = module.title;

  const description = document.createElement("span");
  description.className = "module-card-description";
  description.textContent = module.description;

  const state = document.createElement("span");
  state.className = "module-card-state";
  state.textContent = isAllowed ? "Abrir" : "Sin acceso";

  card.append(title, description, state);

  if (isAllowed) {
    card.addEventListener("click", () => onOpen(module));
  }

  return card;
}

// Draws one card per module. Cards for modules the user cannot use are disabled.
// This only affects what is shown: the backend enforces the real permissions.
export function renderModuleCards(container, allowedKeys, onOpen) {
  container.replaceChildren(
    ...MODULES.map((module) => createCard(module, allowedKeys.includes(module.key), onOpen))
  );
}
