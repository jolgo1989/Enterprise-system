// Human-readable names for each role, in the order they are offered to admins.
export const ROLE_LABELS = {
  pending: "Pendiente de asignación",
  seller: "Vendedor",
  warehouse: "Almacén",
  manager: "Gerente",
  admin: "Administrador",
};

export const ASSIGNABLE_ROLES = Object.keys(ROLE_LABELS);
