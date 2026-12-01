/**
 * Resolves a Compatifont `.ttf` face either from the local working tree (`fonts/<slug>/files/`)
 * or, for bucket-hosted large East Asian families whose `recipe.toml` declares `bucket = "..."`,
 * from the public Hugging Face Bucket with strict SHA-256 verification and local caching.
 */
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, renameSync, rmSync } from "node:fs";
import path from "node:path";

/**
 * @param {Buffer} buffer
 * @returns {string}
 */
function sha256Hex(buffer) {
  return createHash("sha256").update(buffer).digest("hex");
}

/**
 * Extracts a top-level `bucket = "..."` string from `recipe.toml`, or null if absent.
 * @param {string} recipePath
 * @returns {string | null}
 */
export function readRecipeBucket(recipePath) {
  if (!existsSync(recipePath)) {
    return null;
  }
  const text = readFileSync(recipePath, "utf8");
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#")) {
      continue;
    }
    if (line.startsWith("[")) {
      break;
    }
    const match = /^bucket\s*=\s*"([^"]+)"$/.exec(line);
    if (match) {
      return match[1] ?? null;
    }
  }
  return null;
}

/**
 * Resolves and SHA-256-verifies `<slug>/files/<filename>`, downloading from the family's HF
 * Bucket into `target/bucket-cache/` when the `.ttf` is not committed in Git.
 * @param {string} repoDir
 * @param {string} fontsRoot
 * @param {string} slug
 * @param {string} filename
 * @param {string} expectedSha256
 * @returns {{ filePath: string, bytes: Buffer }}
 */
export function resolveFontFile(repoDir, fontsRoot, slug, filename, expectedSha256) {
  const localPath = path.join(fontsRoot, slug, "files", filename);
  if (existsSync(localPath)) {
    const bytes = readFileSync(localPath);
    const actual = sha256Hex(bytes);
    if (actual !== expectedSha256) {
      throw new Error(`${slug}/files/${filename}: SHA-256 differs from compatifont.toml`);
    }
    return { filePath: localPath, bytes };
  }

  const stagingPath = path.join(repoDir, "target", "bucket-files", slug, "files", filename);
  if (existsSync(stagingPath)) {
    const bytes = readFileSync(stagingPath);
    if (sha256Hex(bytes) === expectedSha256) {
      return { filePath: stagingPath, bytes };
    }
  }

  const bucket =
    readRecipeBucket(path.join(fontsRoot, slug, "recipe.toml")) ??
    readRecipeBucket(path.join(repoDir, "fonts", slug, "recipe.toml"));
  if (!bucket) {
    throw new Error(`Missing font file referenced in ${slug}/compatifont.toml: ${filename}`);
  }

  const cacheRoot =
    process.env.COMPATIFONT_BUCKET_CACHE || path.join(repoDir, "target", "bucket-cache");
  const cachedPath = path.join(cacheRoot, "fonts", slug, "files", filename);
  if (existsSync(cachedPath)) {
    const bytes = readFileSync(cachedPath);
    if (sha256Hex(bytes) === expectedSha256) {
      return { filePath: cachedPath, bytes };
    }
  }

  mkdirSync(path.dirname(cachedPath), { recursive: true });
  const url = `https://huggingface.co/buckets/${bucket}/resolve/fonts/${slug}/files/${filename}`;
  const partPath = `${cachedPath}.${process.pid}.part`;
  try {
    execFileSync("curl", ["-fsSL", url, "-o", partPath], { stdio: "pipe" });
    const bytes = readFileSync(partPath);
    const actual = sha256Hex(bytes);
    if (actual !== expectedSha256) {
      throw new Error(
        `SHA-256 mismatch for ${slug}/files/${filename} from bucket ${bucket}: manifest=${expectedSha256}, actual=${actual}`,
      );
    }
    renameSync(partPath, cachedPath);
    return { filePath: cachedPath, bytes };
  } catch (err) {
    rmSync(partPath, { force: true });
    throw err;
  }
}
