export function wireThemeToggle(button: HTMLButtonElement | null): void {
  if (!button) {
    return;
  }
  const modes = ["system", "light", "dark"] as const;
  type Mode = (typeof modes)[number];

  const currentMode = (): Mode => {
    const raw = document.documentElement.dataset.theme;
    return raw === "light" || raw === "dark" ? raw : "system";
  };

  const apply = (mode: Mode): void => {
    if (mode === "system") {
      delete document.documentElement.dataset.theme;
      try {
        localStorage.removeItem("compatifont:theme");
      } catch {
        // Ignore storage errors in private contexts.
      }
    } else {
      document.documentElement.dataset.theme = mode;
      try {
        localStorage.setItem("compatifont:theme", mode);
      } catch {
        // Ignore storage errors in private contexts.
      }
    }
    button.textContent = mode === "system" ? "Auto" : mode === "light" ? "Light" : "Dark";
    button.setAttribute("aria-label", `Color theme: ${mode}`);
  };

  apply(currentMode());
  button.addEventListener("click", () => {
    const idx = modes.indexOf(currentMode());
    const next = modes[(idx + 1) % modes.length]!;
    apply(next);
  });
}
