import { initMotion } from "../motion.js";
import { getCurrentSession, loginUser } from "../services/auth.service.js";
import { initThemeToggle } from "../theme.js";
import {
  focusFirstInvalidField,
  hideMessage,
  initPasswordToggles,
  setFieldError,
  setLoading,
  showMessage,
} from "../ui.js";
import { validateEmail, validateLoginPassword } from "../validators.js";

const DASHBOARD_URL = "/pages/dashboard.html?v=3";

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

  const { ok, message } = await loginUser({
    email: emailInput.value.trim(),
    password: passwordInput.value,
  });

  if (ok) {
    window.location.assign(DASHBOARD_URL);
    return;
  }

  setLoading(submitButton, false);
  showMessage("error", message);
  passwordInput.value = "";
  passwordInput.focus();
});

async function redirectIfSignedIn() {
  const session = await getCurrentSession();
  if (session) window.location.replace(DASHBOARD_URL);
}

initPasswordToggles();
initThemeToggle();
initMotion();
void redirectIfSignedIn();
