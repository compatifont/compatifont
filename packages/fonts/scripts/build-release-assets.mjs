#!/usr/bin/env node
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const scriptsDir = path.dirname(fileURLToPath(import.meta.url));
const pkgDir = path.resolve(scriptsDir, "..");
const repoDir = path.resolve(pkgDir, "..", "..");
const fontsRoot = path.join(repoDir, "fonts");
const outDir = path.join(repoDir, "dist", "release");

const catalogPath = path.join(pkgDir, "dist", "catalog.json");
if (!existsSync(catalogPath)) {
  throw new Error("Run `npm run build` inside packages/fonts first.");
}

const catalog = JSON.parse(readFileSync(catalogPath, "utf8"));
rmSync(outDir, { recursive: true, force: true });
mkdirSync(outDir, { recursive: true });

copyFileSync(catalogPath, path.join(outDir, "index.json"));

const stageAll = path.join(outDir, "_all");
mkdirSync(stageAll, { recursive: true });

for (const family of catalog.families) {
  const familyDir = path.join(fontsRoot, family.slug);
  const stageDir = path.join(outDir, `_stage_${family.slug}`);
  const rootName = `${family.slug}-${family.version}`;
  const stageSub = path.join(stageDir, rootName);
  const allSub = path.join(stageAll, rootName);
  mkdirSync(stageSub, { recursive: true });
  mkdirSync(allSub, { recursive: true });

  for (const file of family.files) {
    const src = path.join(familyDir, "files", file.filename);
    copyFileSync(src, path.join(stageSub, file.filename));
    copyFileSync(src, path.join(allSub, file.filename));
  }
  for (const doc of ["compatifont.toml", "OFL.txt", "FONTLOG.txt", "SHA256SUMS", "README.md"]) {
    const src = path.join(familyDir, doc);
    if (existsSync(src)) {
      copyFileSync(src, path.join(stageSub, doc));
      copyFileSync(src, path.join(allSub, doc));
    }
  }

  const zipPath = path.join(outDir, `${rootName}.zip`);
  execFileSync("python3", [
    "-c",
    "import os, sys, zipfile\n" +
      "root, out = sys.argv[1], sys.argv[2]\n" +
      "with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zf:\n" +
      "  for dirpath, _, files in sorted(os.walk(root)):\n" +
      "    for fn in sorted(files):\n" +
      "      full = os.path.join(dirpath, fn)\n" +
      "      zf.write(full, os.path.relpath(full, root))\n",
    stageDir,
    zipPath,
  ]);
  rmSync(stageDir, { recursive: true, force: true });
}

copyFileSync(path.join(repoDir, "LICENSE"), path.join(stageAll, "LICENSE"));
copyFileSync(catalogPath, path.join(stageAll, "index.json"));
const allZipPath = path.join(outDir, `compatifont-all-${catalog.release}.zip`);
execFileSync("python3", [
  "-c",
  "import os, sys, zipfile\n" +
    "root, out = sys.argv[1], sys.argv[2]\n" +
    "with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zf:\n" +
    "  for dirpath, _, files in sorted(os.walk(root)):\n" +
    "    for fn in sorted(files):\n" +
    "      full = os.path.join(dirpath, fn)\n" +
    "      zf.write(full, os.path.relpath(full, root))\n",
  stageAll,
  allZipPath,
]);
rmSync(stageAll, { recursive: true, force: true });

const assets = readdirSync(outDir)
  .filter((name) => name !== "SHA256SUMS.txt")
  .sort();
const lines = assets.map((name) => {
  const hash = createHash("sha256").update(readFileSync(path.join(outDir, name))).digest("hex");
  return `${hash}  ${name}`;
});
writeFileSync(path.join(outDir, "SHA256SUMS.txt"), lines.join("\n") + "\n", "utf8");

console.log(`Built ${assets.length} release assets + SHA256SUMS.txt in ${outDir}`);
