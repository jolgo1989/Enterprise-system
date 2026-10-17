import {
  validateFullName,
  validateEmail,
  validateNewPassword,
  validatePasswordConfirmation,
} from "../validators.js";
import {
  setFieldError,
  showMessage,
  hideMessage,
  setLoading,
  focusFirstInvalidField,
  initPasswordToggles,
} from "../ui.js";
import { registerUser } from "../services/auth.service.js";
import { initThemeToggle } from "../theme.js";
import { initMotion } from "../motion.js";

const form = document.getElementById("register-form");
const fullNameInput = document.getElementById("full-name");
const emailInput = document.getElementById("email");
const passwordInput = document.getElementById("password");
const confirmInput = document.getElementById("confirm-password");
const submitButton = document.getElementById("submit-button");

function checkFullName() {
  return setFieldError(fullNameInput, validateFullName(fullNameInput.value));
}

function checkEmail() {
  return setFieldError(emailInput, validateEmail(emailInput.value));
}

function checkPassword() {
  return setFieldError(passwordInput, validateNewPassword(passwordInput.value));
}

function checkConfirmation() {
  return setFieldError(
    confirmInput,
    validatePasswordConfirmation(passwordInput.value, confirmInput.value)
  );
}

function validateForm() {
  const results = [checkFullName(), checkEmail(), checkPassword(), checkConfirmation()];
  return results.every(Boolean);
}

fullNameInput.addEventListener("blur", checkFullName);
emailInput.addEventListener("blur", checkEmail);
passwordInput.addEventListener("blur", checkPassword);
confirmInput.addEventListener("blur", checkConfirmation);
passwordInput.addEventListener("input", () => {
  if (confirmInput.value) checkConfirmation();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideMessage();

  if (!validateForm()) {
    focusFirstInvalidField(form);
    return;
  }

  setLoading(submitButton, true, "Creando cuenta...");
  try {
    const result = await registerUser({
      fullName: fullNameInput.value.trim(),
      email: emailInput.value.trim(),
      password: passwordInput.value,
    });

    if (result.status === "not_connected") {
      showMessage(
        "info",
        "Formulario válido. La creación real de la cuenta se implementa en las etapas 5 y 6."
      );
    }
  } catch (error) {
    showMessage("error", "No se pudo crear la cuenta. Inténtalo de nuevo.");
  } finally {
    setLoading(submitButton, false);
  }
});

initPasswordToggles();
initThemeToggle();
initMotion();
