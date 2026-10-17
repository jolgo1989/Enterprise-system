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

function checkEmail() {
  return setFieldError(emailInput, validateEmail(emailInput.value));
}

function checkPassword() {
  return setFieldError(passwordInput, validateLoginPassword(passwordInput.value));
}

function validateForm() {
  const emailOk = checkEmail();
  const passwordOk = checkPassword();
  return emailOk && passwordOk;
}

emailInput.addEventListener("blur", checkEmail);
passwordInput.addEventListener("blur", checkPassword);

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
  } catch {
    showMessage("error", "No se pudo iniciar sesión. Inténtalo de nuevo.");
  } finally {
    setLoading(submitButton, false);
  }
});

initPasswordToggles();
initThemeToggle();
initMotion();
