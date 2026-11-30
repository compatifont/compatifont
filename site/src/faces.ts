import type { CatalogFace, CatalogFont } from "./catalog.generated";

const loaded = new Map<string, Promise<string>>();

/** A CSS family name that only this page uses, so no installed font can answer for it. */
function cssName(prefix: string, ...parts: readonly string[]): string {
  return `${prefix}-${parts.join("-").toLowerCase().replace(/[^a-z0-9]+/g, "-")}`;
}

function remember(key: string, load: () => Promise<string>): Promise<string> {
  const known = loaded.get(key);
  if (known) {
    return known;
  }
  const pending = load();
  loaded.set(key, pending);
  pending.catch(() => loaded.delete(key));
  return pending;
}

/** Loads one face of a Compatifont font from the CDN and returns its CSS family name. */
export function loadFace(font: CatalogFont, face: CatalogFace): Promise<string> {
  const name = cssName("cf", font.slug, face.subfamilyName);
  return remember(name, async () => {
    const fontFace = new FontFace(name, `url("${face.url}") format("truetype")`, {
      weight: String(face.weight),
      style: face.style,
    });
    await fontFace.load();
    document.fonts.add(fontFace);
    return name;
  });
}

/**
 * Loads one face of a font installed on this computer, by its full name, and returns its CSS
 * family name; rejects when the computer does not have it.
 */
export function loadLocalFace(family: string, subfamily: string, face: CatalogFace): Promise<string> {
  const name = cssName("local", family, subfamily);
  const fullNames = subfamily === "Regular" ? [family, `${family} Regular`] : [`${family} ${subfamily}`];
  return remember(name, async () => {
    const source = fullNames.map((fullName) => `local("${fullName}")`).join(", ");
    const fontFace = new FontFace(name, source, { weight: String(face.weight), style: face.style });
    await fontFace.load();
    document.fonts.add(fontFace);
    return name;
  });
}
