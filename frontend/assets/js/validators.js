const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function validateFullName(value) {
  const name = value.trim();
  if (!name) return "Ingresa tu nombre completo.";
  if (name.length < 3) return "El nombre debe tener al menos 3 caracteres.";
  if (name.length > 100) return "El nombre no puede superar los 100 caracteres.";
  return "";
}

export function validateEmail(value) {
  const email = value.trim();
  if (!email) return "Ingresa tu correo electrónico.";
  if (!EMAIL_PATTERN.test(email)) return "Ingresa un correo válido, por ejemplo tu@correo.com.";
  return "";
}

export function validateLoginPassword(value) {
  if (!value) return "Ingresa tu contraseña.";
  return "";
}

export function validateNewPassword(value) {
  if (value.length < 8) return "La contraseña debe tener al menos 8 caracteres.";
  if (!/[A-Za-z]/.test(value) || !/\d/.test(value)) {
    return "La contraseña debe incluir al menos una letra y un número.";
  }
  return "";
}

export function validatePasswordConfirmation(password, confirmation) {
  if (!confirmation) return "Confirma tu contraseña.";
  if (password !== confirmation) return "Las contraseñas no coinciden.";
  return "";
}
