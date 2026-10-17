<script src="/assets/js/theme-init.js"></script>
<script src="https://cdn.jsdelivr.net/npm/motion@12.43.0/dist/motion.js"></script>
<link rel="stylesheet" href="/assets/css/base.css" />

(function () {
  var root = document.documentElement;
  var theme = null;

  try {
    theme = localStorage.getItem("theme");
  } catch (error) {
    theme = null;
  }

  if (theme !== "light" && theme !== "dark") {
    var prefersDark =
      window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    theme = prefersDark ? "dark" : "light";
  }

  root.setAttribute("data-theme", theme);

  var reducedMotion =
    window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  root.setAttribute("data-motion", reducedMotion ? "off" : "on");
})();
