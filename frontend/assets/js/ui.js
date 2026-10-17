export function setFieldError(input, message) {
  const errorElement = document.getElementById(`${input.id}-error`);
  if (errorElement) errorElement.textContent = message;
  input.classList.toggle("is-invalid", Boolean(message));
  input.setAttribute("aria-invalid", message ? "true" : "false");
  return !message;
}

export function showMessage(type, text) {
  const box = document.getElementById("form-message");
  box.textContent = text;
  box.className = `message message-${type}`;
  box.hidden = false;
}

export function hideMessage() {
  const box = document.getElementById("form-message");
  box.hidden = true;
  box.textContent = "";
}

export function setLoading(button, isLoading, loadingText = "Procesando...") {
  if (isLoading) {
    button.dataset.originalText = button.textContent;
    button.textContent = loadingText;
  } else if (button.dataset.originalText) {
    button.textContent = button.dataset.originalText;
  }
  button.disabled = isLoading;
}

export function focusFirstInvalidField(form) {
  const firstInvalid = form.querySelector(".is-invalid");
  if (firstInvalid) firstInvalid.focus();
}

export function initPasswordToggles() {
  document.querySelectorAll(".toggle-password").forEach((button) => {
    button.addEventListener("click", () => {
      const input = document.getElementById(button.dataset.target);
      const shouldShow = input.type === "password";
      input.type = shouldShow ? "text" : "password";
      button.textContent = shouldShow ? "Ocultar" : "Mostrar";
      button.setAttribute(
        "aria-label",
        shouldShow ? "Ocultar contraseña" : "Mostrar contraseña"
      );
    });
  });
}
