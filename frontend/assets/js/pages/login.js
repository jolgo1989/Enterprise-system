import { validateEmail, validateLoginPassword } from "../validators.js";
import {
  setFieldError,
  showMessage,
  hideMessage,
  setLoading,
  focusFirstInvalidField,
  initPasswordToggles,
} from "../ui.js";
import { loginUser } from "../services/auth.service.js";
import { initThemeToggle } from "../theme.js";
import { initMotion } from "../motion.js";

const form = document.getElementById("login-form");
const emailInput = document.getElementById("email");
const passwordInput = document.getElementById("password");
const submitButton = document.getElementById("submit-button");

function validateForm() {
  const emailOk = setFieldError(emailInput, validateEmail(emailInput.value));
  const passwordOk = setFieldError(passwordInput, validateLoginPassword(passwordInput.value));
  return emailOk && passwordOk;
}

emailInput.addEventListener("blur", () => {
  setFieldError(emailInput, validateEmail(emailInput.value));
});

passwordInput.addEventListener("blur", () => {
  setFieldError(passwordInput, validateLoginPassword(passwordInput.value));
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideMessage();

  if (!validateForm()) {
    focusFirstInvalidField(form);
    return;
  }

  setLoading(submitButton, true, "Ingresando...");
  try {
    const result = await loginUser({
      email: emailInput.value.trim(),
      password: passwordInput.value,
    });

    if (result.status === "not_connected") {
      showMessage(
        "info",
        "Formulario válido. La conexión con el servidor se implementa en las etapas 5 y 6."
      );
    }
  } catch (error) {
    showMessage("error", "No se pudo iniciar sesión. Inténtalo de nuevo.");
  } finally {
    setLoading(submitButton, false);
  }
});

initPasswordToggles();
initThemeToggle();
initMotion();
