import { FONTS } from "./catalog.generated";
import { mountComparison } from "./compare";
import { wireCopyButtons } from "./copy";
import { loadFace } from "./faces";

/** The specimen: every size set in the chosen style, loaded from the CDN, with the reader's text. */
function wireSpecimen(slug: string): void {
  const font = FONTS.find((candidate) => candidate.slug === slug);
  const specimen = document.querySelector<HTMLElement>("[data-specimen]");
  const input = document.querySelector<HTMLInputElement>("[data-specimen-text]");
  if (!font || !specimen || !input) {
    return;
  }
  const fallback = specimen.style.fontFamily;
  let request = 0;
  const show = async (index: number): Promise<void> => {
    const face = font.faces[index];
    if (!face) {
      return;
    }
    const id = ++request;
    specimen.style.fontWeight = String(face.weight);
    specimen.style.fontStyle = face.style;
    try {
      const family = await loadFace(font, face);
      if (id === request) {
        specimen.style.fontFamily = `"${family}", ${fallback}`;
      }
    } catch {
      // The CDN cannot be reached; the specimen keeps the fallback font.
    }
  };
  let loaded = false;
  const loadInitial = (): void => {
    if (loaded) {
      return;
    }
    loaded = true;
    const checked = document.querySelector<HTMLInputElement>('input[name="style"]:checked');
    void show(checked ? Number(checked.value) : 0);
  };
  for (const radio of document.querySelectorAll<HTMLInputElement>('input[name="style"]')) {
    radio.addEventListener("change", () => {
      loaded = true;
      void show(Number(radio.value));
    });
  }
  input.addEventListener("focus", loadInitial, { once: true });
  input.addEventListener("input", () => {
    loadInitial();
    for (const line of specimen.querySelectorAll("p")) {
      line.textContent = input.value;
    }
  });
  const section = specimen.closest("section") ?? specimen;
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          observer.disconnect();
          loadInitial();
        }
      },
      { rootMargin: "150px 0px" },
    );
    observer.observe(section);
  } else {
    loadInitial();
  }
}

wireCopyButtons();
const slug = document.body.dataset.slug;
if (slug) {
  wireSpecimen(slug);
}
for (const host of document.querySelectorAll<HTMLElement>("[data-compare]")) {
  mountComparison(host);
}
