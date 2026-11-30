const LABEL = "Copy";
const SHOWN_MS = 1600;

/** Gives every `[data-copy]` button the text of the code beside it. */
export function wireCopyButtons(root: ParentNode = document): void {
  for (const button of root.querySelectorAll<HTMLButtonElement>("button[data-copy]")) {
    button.addEventListener("click", async () => {
      const text = button.closest(".code")?.querySelector("code")?.textContent ?? "";
      try {
        await navigator.clipboard.writeText(text);
        button.textContent = "Copied";
      } catch {
        button.textContent = "Select and copy";
      }
      window.setTimeout(() => {
        button.textContent = LABEL;
      }, SHOWN_MS);
    });
  }
}
