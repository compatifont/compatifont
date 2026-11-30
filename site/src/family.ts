import { FAMILIES } from "./data.generated.js";
import { loadPreviewFace } from "./loader.js";
import { wireThemeToggle } from "./theme.js";

wireThemeToggle(document.getElementById("theme-toggle") as HTMLButtonElement | null);

const slug = document.body.dataset.familySlug;
const family = FAMILIES.find((f) => f.slug === slug);
const faceSelect = document.getElementById("family-face-select") as HTMLSelectElement | null;
const sizeInput = document.getElementById("family-size") as HTMLInputElement | null;
const sizeOut = document.getElementById("family-size-out");
const specimen = document.getElementById("family-specimen");
const status = document.getElementById("face-status");

if (family && faceSelect && sizeInput && specimen) {
  let reqCounter = 0;

  const loadSelected = async (): Promise<void> => {
    const face = family.faces[Number(faceSelect.value) || 0] ?? family.faces[0];
    if (!face) {
      return;
    }
    const id = ++reqCounter;
    if (status) {
      status.textContent = `Loading ${face.filename}…`;
    }
    try {
      const cssName = await loadPreviewFace(family, face);
      if (id !== reqCounter) {
        return;
      }
      specimen.style.fontFamily = `"${cssName}", var(--sans)`;
      specimen.style.fontWeight = String(face.weight);
      specimen.style.fontStyle = face.style;
      if (status) {
        status.textContent = `Loaded ${face.subfamilyName}`;
      }
    } catch {
      if (id === reqCounter && status) {
        status.textContent = "Preview unavailable offline";
      }
    }
  };

  faceSelect.addEventListener("change", () => {
    void loadSelected();
  });
  sizeInput.addEventListener("input", () => {
    specimen.style.fontSize = `${sizeInput.value}px`;
    if (sizeOut) {
      sizeOut.textContent = `${sizeInput.value}px`;
    }
  });
  specimen.style.fontSize = `${sizeInput.value}px`;
  void loadSelected();
}
