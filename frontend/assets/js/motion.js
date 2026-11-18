const motion = window.Motion;
const { animate, hover, press, stagger } = motion ?? {};

const EASE_OUT = [0.22, 1, 0.36, 1];
const EASE_IN = [0.4, 0, 1, 1];
const SPRING = { type: "spring", stiffness: 420, damping: 26 };

export function prefersReducedMotion() {
  return window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches ?? false;
}

export function canAnimate() {
  return Boolean(motion) && !prefersReducedMotion();
}

function setMotionState(state) {
  document.documentElement.dataset.motion = state;
}

/* ---------- Small reusable effects ---------- */

export function animateIn(element, { y = -8, duration = 0.3 } = {}) {
  if (!canAnimate()) return;
  animate(element, { opacity: [0, 1], y: [y, 0] }, { duration, ease: EASE_OUT });
}

export function shake(elements) {
  if (!canAnimate() || elements.length === 0) return;
  animate(elements, { x: [0, -8, 8, -5, 5, 0] }, { duration: 0.45, ease: "easeInOut" });
}

export function startSpinner(element) {
  if (!canAnimate()) return null;
  return animate(element, { rotate: 360 }, { duration: 0.8, ease: "linear", repeat: Infinity });
}

export function spinElement(element) {
  if (!canAnimate()) return;
  animate(element, { rotate: [0, 360] }, { duration: 0.6, ease: EASE_OUT });
}

/* ---------- Theme change: circular reveal ---------- */

export async function transitionTheme(update, origin) {
  if (prefersReducedMotion()) {
    update();
    return;
  }

  const root = document.documentElement;
  const supportsViewTransition = typeof document.startViewTransition === "function";

  // Fallback: smooth color fade with CSS when the reveal is not available.
  if (!motion || !supportsViewTransition) {
    root.classList.add("theme-fade");
    update();
    window.setTimeout(() => root.classList.remove("theme-fade"), 500);
    return;
  }

  const radius = Math.hypot(
    Math.max(origin.x, window.innerWidth - origin.x),
    Math.max(origin.y, window.innerHeight - origin.y),
  );

  const transition = document.startViewTransition(update);

  try {
    await transition.ready;
    animate(
      root,
      {
        clipPath: [
          `circle(0px at ${origin.x}px ${origin.y}px)`,
          `circle(${radius}px at ${origin.x}px ${origin.y}px)`,
        ],
      },
      {
        duration: 0.7,
        ease: EASE_OUT,
        pseudoElement: "::view-transition-new(root)",
      },
    );
    await transition.finished;
  } catch {
    // If the transition is skipped, the theme was already applied by `update`.
  }
}

/* ---------- Hover and press on buttons ---------- */

function attachGestures(selector, { hoverScale = 1.03, pressScale = 0.97 } = {}) {
  hover(selector, (element) => {
    if (element.disabled) return;
    animate(element, { scale: hoverScale }, SPRING);
    return () => animate(element, { scale: 1 }, SPRING);
  });

  press(selector, (element) => {
    if (element.disabled) return;
    animate(element, { scale: pressScale }, { duration: 0.12, ease: EASE_OUT });
    return () => {
      const target = element.matches(":hover") ? hoverScale : 1;
      animate(element, { scale: target }, SPRING);
    };
  });
}

function enableInteractions() {
  if (!canAnimate()) return;
  attachGestures(".btn-primary, .btn-secondary", { hoverScale: 1.02, pressScale: 0.97 });
  attachGestures(".toggle-password", { hoverScale: 1.06, pressScale: 0.94 });
  attachGestures(".theme-toggle", { hoverScale: 1.1, pressScale: 0.92 });
  attachGestures(".module-card:not(:disabled)", { hoverScale: 1.02, pressScale: 0.98 });
}

/* ---------- Page entrance ---------- */

function collectTargets(group) {
  return [...group.children]
    .flatMap((child) => (child.hasAttribute("data-enter-group") ? collectTargets(child) : [child]))
    .filter((element) => !element.hidden);
}

async function playEntrance() {
  if (!canAnimate()) {
    setMotionState("off");
    return;
  }

  try {
    const entranceAnimations = [...document.querySelectorAll("[data-enter]")].map((element) =>
      animate(
        element,
        { opacity: [0, 1], y: [24, 0], scale: [0.98, 1] },
        { duration: 0.6, ease: EASE_OUT },
      ),
    );

    const topLevelGroups = [...document.querySelectorAll("[data-enter-group]")].filter(
      (group) => !group.parentElement.closest("[data-enter-group]"),
    );

    const groupAnimations = topLevelGroups.flatMap((group) => {
      const targets = collectTargets(group);
      if (targets.length === 0) return [];
      return [
        animate(
          targets,
          { opacity: [0, 1], y: [14, 0] },
          {
            duration: 0.5,
            delay: stagger(0.05, { startDelay: 0.2 }),
            ease: EASE_OUT,
          },
        ),
      ];
    });

    await Promise.all(
      [...entranceAnimations, ...groupAnimations].map((animation) => animation.finished),
    );
  } catch {
    // Never leave the page hidden if an animation fails.
  } finally {
    setMotionState("done");
  }
}

/* ---------- Page exit (login <-> register) ---------- */

function initPageTransitions() {
  if (!canAnimate()) return;
  let isLeaving = false;

  document.querySelectorAll("a[data-page-link]").forEach((link) => {
    link.addEventListener("click", async (event) => {
      const modified = event.metaKey || event.ctrlKey || event.shiftKey || event.button !== 0;
      if (modified || isLeaving) return;

      event.preventDefault();
      isLeaving = true;

      const card = document.querySelector("[data-enter]");
      try {
        if (card) {
          await animate(
            card,
            { opacity: 0, y: -12, scale: 0.98 },
            { duration: 0.25, ease: EASE_IN },
          ).finished;
        }
      } finally {
        window.location.href = link.href;
      }
    });
  });

  // When the browser restores a page from its back/forward cache, show it again.
  window.addEventListener("pageshow", (event) => {
    if (!event.persisted) return;
    isLeaving = false;
    setMotionState("off");
    document.querySelectorAll("[data-enter]").forEach((element) => {
      element.style.opacity = "1";
      element.style.transform = "none";
    });
  });
}

/* ---------- Public entry point ---------- */

export function initMotion() {
  enableInteractions();
  initPageTransitions();
  playEntrance();
}
