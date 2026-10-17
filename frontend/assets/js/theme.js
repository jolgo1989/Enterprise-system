const STORAGE_KEY = "theme";

function getCurrentTheme() {
  return document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
}

function updateButton(theme) {
  const button = document.getElementById("theme-toggle");
  if (!button) return;
  const label = theme === "dark" ? "Cambiar a modo claro" : "Cambiar a modo oscuro";
  button.setAttribute("aria-label", label);
  button.setAttribute("title", label);
}

function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  try {
    localStorage.setItem(STORAGE_KEY, theme);
  } catch (error) {
    // Storage can be blocked (private mode); the theme still changes for this visit.
  }
  updateButton(theme);
}

export function initThemeToggle() {
  const button = document.getElementById("theme-toggle");
  if (!button) return;

  updateButton(getCurrentTheme());
  button.addEventListener("click", () => {
    applyTheme(getCurrentTheme() === "dark" ? "light" : "dark");
  });
}

