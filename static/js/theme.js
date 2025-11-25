(() => {
  const STORAGE_KEY = "steelquote-theme";
  const root = document.documentElement;

  const getPreferredScheme = () => {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === "light" || saved === "dark") {
      return saved;
    }
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  };

  const applyScheme = (scheme) => {
    if (scheme === "dark") {
      root.classList.add("dark");
      root.dataset.theme = "dark";
    } else {
      root.classList.remove("dark");
      root.dataset.theme = "light";
    }
  };

  const setScheme = (scheme) => {
    localStorage.setItem(STORAGE_KEY, scheme);
    applyScheme(scheme);
    document.dispatchEvent(new CustomEvent("theme:updated", { detail: { scheme } }));
  };

  applyScheme(getPreferredScheme());

  window.SteelQuoteTheme = {
    toggle() {
      const current = root.classList.contains("dark") ? "dark" : "light";
      setScheme(current === "dark" ? "light" : "dark");
    },
    set: setScheme,
    get: () => (root.classList.contains("dark") ? "dark" : "light")
  };
})();
