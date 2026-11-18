import { initMotion } from "../motion.js";
import { getCurrentSession, registerUser } from "../services/auth.service.js";
import { initThemeToggle } from "../theme.js";
import {
  focusFirstInvalidField,
  hideMessage,
  initPasswordToggles,
  setFieldError,
  setLoading,
  showMessage,
} from "../ui.js";
import {
  validateEmail,
  validateFullName,
  validateNewPassword,
  validatePasswordConfirmation,
} from "../validators.js";

const DASHBOARD_URL = "/pages/dashboard.html?v=3";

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
    validatePasswordConfirmation(passwordInput.value, confirmInput.value),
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

  const { ok, message, needsEmailConfirmation } = await registerUser({
    fullName: fullNameInput.value.trim(),
    email: emailInput.value.trim(),
    password: passwordInput.value,
  });

  if (!ok) {
    setLoading(submitButton, false);
    showMessage("error", message);
    return;
  }

  if (needsEmailConfirmation) {
    setLoading(submitButton, false);
    form.reset();
    showMessage(
      "success",
      "Cuenta creada. Revisa tu correo para confirmarla antes de iniciar sesión.",
    );
    return;
  }

  window.location.assign(DASHBOARD_URL);
});

async function redirectIfSignedIn() {
  const session = await getCurrentSession();
  if (session) window.location.replace(DASHBOARD_URL);
}

initPasswordToggles();
initThemeToggle();
initMotion();
void redirectIfSignedIn();
