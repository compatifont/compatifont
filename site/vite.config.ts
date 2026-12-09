import { existsSync, readdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";

const siteDir = path.dirname(fileURLToPath(import.meta.url));

/** The home page, 404 page, and each font's page that scripts/generate.mjs wrote. */
function pages(): Record<string, string> {
  const inputs: Record<string, string> = {
    home: path.join(siteDir, "index.html"),
    notFound: path.join(siteDir, "404.html"),
  };
  const fontsDir = path.join(siteDir, "fonts");
  if (existsSync(fontsDir)) {
    for (const entry of readdirSync(fontsDir, { withFileTypes: true })) {
      if (entry.isFile() && entry.name.endsWith(".html")) {
        const slug = entry.name.slice(0, -".html".length);
        inputs[`font-${slug}`] = path.join(fontsDir, entry.name);
      }
    }
  }
  return inputs;
}

export default defineConfig({
  root: siteDir,
  publicDir: path.join(siteDir, "public"),
  build: {
    outDir: path.join(siteDir, "dist"),
    emptyOutDir: true,
    rollupOptions: { input: pages() },
  },
});
