"use strict";

(() => {
  const root = document.documentElement;

  let theme = null;
  try {
    theme = localStorage.getItem("theme");
  } catch {
    // Storage can be blocked (private mode); fall back to the system preference.
  }

  if (theme !== "light" && theme !== "dark") {
    const prefersDark = window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false;
    theme = prefersDark ? "dark" : "light";
  }

  root.setAttribute("data-theme", theme);

  const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
  root.setAttribute("data-motion", reducedMotion ? "off" : "on");
})();
