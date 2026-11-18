// biome-ignore lint/suspicious/noRedundantUseStrict: classic script loaded before ES modules.
"use strict";

(() => {
  const root = document.documentElement;
  const STORAGE_KEY = "theme";

  const getSystemTheme = () =>
    window.matchMedia?.("(prefers-color-scheme: dark)")?.matches ? "dark" : "light";

  const readStoredTheme = () => {
    try {
      const theme = localStorage.getItem(STORAGE_KEY);
      return theme === "light" || theme === "dark" ? theme : null;
    } catch {
      // Storage can be blocked (private mode); fall back to the system preference.
      return null;
    }
  };

  const applyTheme = (theme) => {
    root.setAttribute("data-theme", theme);

    const button = document.getElementById("theme-toggle");
    if (!button) return;

    const label = theme === "dark" ? "Cambiar a modo claro" : "Cambiar a modo oscuro";
    button.setAttribute("aria-label", label);
    button.setAttribute("title", label);
  };

  // localStorage is the single source of truth across every page.
  applyTheme(readStoredTheme() ?? getSystemTheme());

  // Re-apply it when the page is restored from the back/forward cache or when
  // another tab changes the preference.
  const syncTheme = () => applyTheme(readStoredTheme() ?? getSystemTheme());

  window.addEventListener("pageshow", syncTheme);
  window.addEventListener("storage", (event) => {
    if (event.key === STORAGE_KEY || event.key === null) syncTheme();
  });

  const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
  root.setAttribute("data-motion", reducedMotion ? "off" : "on");
})();
