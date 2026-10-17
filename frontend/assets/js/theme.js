import { transitionTheme, spinElement } from "./motion.js";

const STORAGE_KEY = "theme";
let isSwitching = false;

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

  button.addEventListener("click", async () => {
    if (isSwitching) return;
    isSwitching = true;

    const nextTheme = getCurrentTheme() === "dark" ? "light" : "dark";
    const rect = button.getBoundingClientRect();
    const origin = { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 };

    spinElement(button);
    try {
      await transitionTheme(() => applyTheme(nextTheme), origin);
    } finally {
      isSwitching = false;
    }
  });
}
