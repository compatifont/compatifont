import { CDN_BASE_URL, RAW_FALLBACK_BASE_URL, type SiteFace, type SiteFamily } from "./data.generated.js";

const loadedFaces = new Map<string, Promise<string>>();

function faceCssName(family: SiteFamily, face: SiteFace): string {
  return `cf-preview-${family.slug}-${face.postScriptName.replace(/[^a-zA-Z0-9_-]/g, "")}`;
}

function candidateUrls(family: SiteFamily, face: SiteFace): string[] {
  const rel = `${family.slug}/files/${face.filename}`;
  const urls: string[] = [];
  if (import.meta.env.DEV) {
    urls.push(`/local-fonts/${rel}`);
  }
  urls.push(`${CDN_BASE_URL}/${rel}`);
  urls.push(`${RAW_FALLBACK_BASE_URL}/${rel}`);
  return urls;
}

/** Dynamically loads a Compatifont face into `document.fonts` and returns its CSS font-family name. */
export function loadPreviewFace(family: SiteFamily, face: SiteFace): Promise<string> {
  const cssName = faceCssName(family, face);
  const existing = loadedFaces.get(cssName);
  if (existing) {
    return existing;
  }

  const pending = (async () => {
    let lastError: unknown;
    for (const url of candidateUrls(family, face)) {
      try {
        const res = await fetch(url);
        if (!res.ok) {
          throw new Error(`HTTP ${res.status}`);
        }
        const buf = await res.arrayBuffer();
        const fontFace = new FontFace(cssName, buf, {
          weight: String(face.weight),
          style: face.style,
        });
        await fontFace.load();
        document.fonts.add(fontFace);
        return cssName;
      } catch (err) {
        lastError = err;
      }
    }
    loadedFaces.delete(cssName);
    throw lastError instanceof Error ? lastError : new Error("Failed to load preview font");
  })();

  loadedFaces.set(cssName, pending);
  return pending;
}

export function formatBytes(bytes: number): string {
  if (bytes >= 1024 * 1024) {
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }
  return `${Math.round(bytes / 1024)} KB`;
}
