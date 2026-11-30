import { FONTS } from "./catalog.generated";
import { mountComparison } from "./compare";
import { wireCopyButtons } from "./copy";
import { loadLocalFace } from "./faces";

/** Draws the matched font from this computer over the opening plate, when it has the font. */
async function overlayPlate(plate: HTMLElement): Promise<void> {
  const matched = plate.dataset.matched;
  const subfamily = plate.dataset.subfamily;
  const face = FONTS.find((font) => font.matched === matched)?.faces.find((candidate) => candidate.subfamilyName === subfamily);
  if (!matched || !subfamily || !face) {
    return;
  }
  try {
    const family = await loadLocalFace(matched, subfamily, face);
    plate.style.setProperty("--matched-family", `"${family}"`);
    plate.classList.add("has-matched");
    plate.querySelector<HTMLElement>(".plate-note")?.removeAttribute("hidden");
  } catch {
    // The computer lacks the matched font; the plate shows Arimo CF alone.
  }
}

wireCopyButtons();
const plate = document.getElementById("plate");
if (plate) {
  void overlayPlate(plate);
}
for (const host of document.querySelectorAll<HTMLElement>("[data-compare]")) {
  mountComparison(host);
}
