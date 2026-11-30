import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig, type Plugin } from "vite";

const siteDir = path.dirname(fileURLToPath(import.meta.url));
const repoDir = path.resolve(siteDir, "..");

function collectHtmlInputs(): Record<string, string> {
  const inputs: Record<string, string> = {
    main: path.join(siteDir, "index.html"),
  };
  const fontsPagesDir = path.join(siteDir, "fonts");
  if (existsSync(fontsPagesDir)) {
    for (const entry of readdirSync(fontsPagesDir, { withFileTypes: true })) {
      if (!entry.isDirectory()) {
        continue;
      }
      const page = path.join(fontsPagesDir, entry.name, "index.html");
      if (existsSync(page)) {
        inputs[`font-${entry.name}`] = page;
      }
    }
  }
  return inputs;
}

function localFontPreviewPlugin(): Plugin {
  return {
    name: "compatifont-local-preview-fonts",
    configureServer(server) {
      server.middlewares.use("/local-fonts", (req, res, next) => {
        const clean = (req.url ?? "").replace(/^\/+/, "").split("?")[0] ?? "";
        const target = path.resolve(repoDir, "fonts", clean);
        const fontsRoot = path.resolve(repoDir, "fonts");
        if (!target.startsWith(fontsRoot + path.sep) || !existsSync(target)) {
          next();
          return;
        }
        res.setHeader("Content-Type", "font/ttf");
        res.setHeader("Access-Control-Allow-Origin", "*");
        res.end(readFileSync(target));
      });
    },
  };
}

export default defineConfig({
  root: siteDir,
  publicDir: path.join(siteDir, "public"),
  plugins: [localFontPreviewPlugin()],
  build: {
    outDir: path.join(siteDir, "dist"),
    emptyOutDir: true,
    rollupOptions: {
      input: collectHtmlInputs(),
    },
  },
});
