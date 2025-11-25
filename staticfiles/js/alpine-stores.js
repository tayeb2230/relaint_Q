document.addEventListener("alpine:init", () => {
  Alpine.store("theme", {
    scheme: window.SteelQuoteTheme?.get?.() ?? "light",
    toggle() {
      window.SteelQuoteTheme?.toggle();
      this.scheme = window.SteelQuoteTheme?.get?.() ?? this.scheme;
    },
    set(scheme) {
      window.SteelQuoteTheme?.set?.(scheme);
      this.scheme = scheme;
    }
  });

  Alpine.store("toasts", {
    items: [],
    add({ message, type = "info", timeout = 4000 }) {
      const id = crypto.randomUUID();
      this.items.push({ id, message, type });
      setTimeout(() => this.remove(id), timeout);
    },
    remove(id) {
      this.items = this.items.filter((item) => item.id !== id);
    }
  });
});
