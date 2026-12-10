// Theme: System, Light or Dark, with marimo's palettes (css/style.css).
// build.py inlines this script in <head>, so the theme is set before the page paints.
// The choice comes from #theme=light|dark|system in the URL if present (a notebook can open
// the page in its own theme), else from this browser's saved choice, else System.
(function boltCalcTheme() {
  const STORAGE_KEY = "boltCalculatorTheme_v1";
  const CHOICES = ["system", "light", "dark"];
  const media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function fromUrl() {
    const match = window.location.hash.match(/[#&]theme=(system|light|dark)\b/);
    return match ? match[1] : null;
  }

  function saved() {
    try {
      const value = localStorage.getItem(STORAGE_KEY);
      return CHOICES.includes(value) ? value : null;
    } catch (_error) {
      return null;
    }
  }

  let choice = fromUrl() || saved() || "system";

  function resolved() {
    if (choice !== "system") return choice;
    return media && media.matches ? "dark" : "light";
  }

  function apply() {
    document.documentElement.dataset.theme = resolved();
    document.documentElement.dataset.themeChoice = choice;
    for (const button of document.querySelectorAll("[data-theme-choice]")) {
      button.setAttribute("aria-pressed", String(button.dataset.themeChoice === choice));
    }
  }

  function choose(value) {
    choice = CHOICES.includes(value) ? value : "system";
    try {
      localStorage.setItem(STORAGE_KEY, choice);
    } catch (_error) {
      // Private windows may refuse storage; the choice still applies to this page.
    }
    apply();
  }

  apply();
  if (media && media.addEventListener) {
    media.addEventListener("change", () => {
      if (choice === "system") apply();
    });
  }
  window.addEventListener("hashchange", () => {
    const value = fromUrl();
    if (value) {
      choice = value;
      apply();
    }
  });
  document.addEventListener("DOMContentLoaded", () => {
    for (const button of document.querySelectorAll("[data-theme-choice]")) {
      button.addEventListener("click", () => choose(button.dataset.themeChoice));
    }
    apply();
  });

  window.BoltCalcTheme = { choose, current: () => choice, resolved };
})();
