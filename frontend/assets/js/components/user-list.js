import { ASSIGNABLE_ROLES, ROLE_LABELS } from "../roles.js";
import { setLoading } from "../ui.js";

function createRow(user, isSelf, onSave) {
  let savedRole = user.role;

  const row = document.createElement("li");
  row.className = "user-row";

  const info = document.createElement("div");
  info.className = "user-info";

  const name = document.createElement("span");
  name.className = "user-name";
  name.textContent = isSelf ? `${user.full_name} (tú)` : user.full_name;

  const email = document.createElement("span");
  email.className = "user-email";
  email.textContent = user.email ?? "Sin correo";

  info.append(name, email);

  const controls = document.createElement("div");
  controls.className = "user-controls";

  const select = document.createElement("select");
  select.className = "user-role-select";
  select.setAttribute("aria-label", `Rol de ${user.full_name}`);
  // An admin cannot change their own role (the backend refuses it too).
  select.disabled = isSelf;

  for (const role of ASSIGNABLE_ROLES) {
    const option = document.createElement("option");
    option.value = role;
    option.textContent = ROLE_LABELS[role];
    select.append(option);
  }
  select.value = user.role;

  const save = document.createElement("button");
  save.type = "button";
  save.className = "btn user-save";
  save.textContent = "Guardar";
  save.disabled = true;

  select.addEventListener("change", () => {
    save.disabled = select.value === savedRole;
  });

  save.addEventListener("click", async () => {
    setLoading(save, true, "Guardando...");
    const saved = await onSave(user, select.value);
    setLoading(save, false);

    if (saved) {
      savedRole = select.value;
    } else {
      select.value = savedRole;
    }
    save.disabled = select.value === savedRole;
  });

  controls.append(select, save);
  row.append(info, controls);
  return row;
}

// Draws one row per user. `onSave(user, newRole)` must resolve to true when saved.
export function renderUserList(container, users, currentUserId, onSave) {
  container.replaceChildren(
    ...users.map((user) => createRow(user, user.id === currentUserId, onSave))
  );
}
