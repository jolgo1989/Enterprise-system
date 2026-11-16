import { animateIn, shake, startSpinner } from "./motion.js";

const spinnerByButton = new WeakMap();

export function setFieldError(input, message) {
  const errorElement = document.getElementById(`${input.id}-error`);
  const previous = errorElement?.textContent ?? "";

  if (errorElement) {
    errorElement.textContent = message;
    if (message && message !== previous) {
      animateIn(errorElement, { y: -4, duration: 0.25 });
    }
  }

  input.classList.toggle("is-invalid", Boolean(message));
  input.setAttribute("aria-invalid", message ? "true" : "false");
  return !message;
}

export function showMessage(type, text) {
  const box = document.getElementById("form-message");
  if (!box) return;
  box.textContent = text;
  box.className = `message message-${type}`;
  box.hidden = false;
  animateIn(box, { y: -8, duration: 0.35 });
}

export function hideMessage() {
  const box = document.getElementById("form-message");
  if (!box) return;
  box.hidden = true;
  box.textContent = "";
}

export function setLoading(button, isLoading, loadingText = "Procesando...") {
  if (isLoading) {
    button.dataset.originalText = button.textContent;

    const spinner = document.createElement("span");
    spinner.className = "spinner";
    spinner.setAttribute("aria-hidden", "true");

    const label = document.createElement("span");
    label.textContent = loadingText;

    button.replaceChildren(spinner, label);
    spinnerByButton.set(button, startSpinner(spinner));
  } else {
    spinnerByButton.get(button)?.stop();
    spinnerByButton.delete(button);
    if (button.dataset.originalText) {
      button.textContent = button.dataset.originalText;
    }
  }

  button.disabled = isLoading;
  button.setAttribute("aria-busy", String(isLoading));
}

export function focusFirstInvalidField(form) {
  const invalidInputs = [...form.querySelectorAll(".is-invalid")];
  if (invalidInputs.length === 0) return;

  shake(invalidInputs.map((input) => input.closest(".password-wrapper") ?? input));
  invalidInputs[0].focus();
}

export function initPasswordToggles() {
  document.querySelectorAll(".toggle-password").forEach((button) => {
    button.addEventListener("click", () => {
      const input = document.getElementById(button.dataset.target);
      if (!input) return;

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
