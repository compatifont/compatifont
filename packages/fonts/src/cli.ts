#!/usr/bin/env node
import { createHash } from "node:crypto";
import { existsSync } from "node:fs";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  CATALOG,
  DEFAULT_BASE_URL,
  type FontFamily,
  fontUrl,
  resolveFamily,
} from "./index.js";

export interface SyncOptions {
  readonly outDir: string;
  readonly families?: readonly string[];
  readonly baseUrl?: string;
  readonly verify?: boolean;
  readonly force?: boolean;
  readonly fetch?: typeof globalThis.fetch;
}

export interface SyncResult {
  readonly families: number;
  readonly downloaded: number;
  readonly skipped: number;
  readonly totalBytes: number;
}

function sha256Hex(bytes: Uint8Array): string {
  return createHash("sha256").update(bytes).digest("hex");
}

function selectFamilies(requested?: readonly string[]): FontFamily[] {
  if (!requested || requested.length === 0) {
    return [...CATALOG];
  }
  const seen = new Set<string>();
  const selected: FontFamily[] = [];
  for (const name of requested) {
    const trimmed = name.trim();
    if (!trimmed) {
      continue;
    }
    const family = resolveFamily(trimmed);
    if (!family) {
      throw new Error(
        `Unknown Compatifont family "${trimmed}". Run with --list to see available families.`,
      );
    }
    if (!seen.has(family.slug)) {
      seen.add(family.slug);
      selected.push(family);
    }
  }
  return selected;
}

/** Downloads and SHA-256-verifies Compatifont `.ttf` faces into `<outDir>/<slug>/files/<File>.ttf`. */
export async function syncFonts(options: SyncOptions): Promise<SyncResult> {
  const families = selectFamilies(options.families);
  const baseUrl = options.baseUrl ?? DEFAULT_BASE_URL;
  const verify = options.verify ?? true;
  const force = options.force ?? false;
  const fetchImpl = options.fetch ?? globalThis.fetch;

  let downloaded = 0;
  let skipped = 0;
  let totalBytes = 0;

  for (const family of families) {
    const filesDir = path.join(options.outDir, family.slug, "files");
    await mkdir(filesDir, { recursive: true });

    for (const file of family.files) {
      const destPath = path.join(filesDir, file.filename);
      if (!force && existsSync(destPath)) {
        const existing = await readFile(destPath);
        if (!verify || sha256Hex(existing) === file.sha256) {
          skipped += 1;
          totalBytes += existing.byteLength;
          continue;
        }
      }

      const url = fontUrl(family, file, baseUrl);
      const response = await fetchImpl(url);
      if (!response.ok) {
        throw new Error(
          `Failed to download ${file.filename} from ${url}: HTTP ${response.status}`,
        );
      }
      const bytes = new Uint8Array(await response.arrayBuffer());
      if (verify) {
        const actual = sha256Hex(bytes);
        if (actual !== file.sha256) {
          throw new Error(
            `SHA-256 mismatch for ${file.filename}: expected ${file.sha256}, got ${actual}`,
          );
        }
      }
      await writeFile(destPath, bytes);
      downloaded += 1;
      totalBytes += bytes.byteLength;
    }
  }

  return {
    families: families.length,
    downloaded,
    skipped,
    totalBytes,
  };
}

function printUsage(): void {
  console.log(`Usage:
  npx @compatifont/fonts sync --out <dir> [options]
  npx @compatifont/fonts --list

Options:
  --out <dir>              Destination directory (writes <dir>/<slug>/files/<File>.ttf)
  --families <list>        Comma-separated Compatifont or Office family names (default: all 13)
  --base-url <url>         Override font mirror URL (default: ${DEFAULT_BASE_URL})
  --force                  Re-download files even if already present and verified
  --no-verify              Skip SHA-256 verification (not recommended)
  --list                   List all available Compatifont families and compatible targets
  -h, --help               Show this help text`);
}

function parseSyncArgs(argv: readonly string[]): {
  outDir: string;
  families?: string[];
  baseUrl?: string;
  verify: boolean;
  force: boolean;
} {
  let outDir = "";
  const families: string[] = [];
  let baseUrl: string | undefined;
  let verify = true;
  let force = false;

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i]!;
    if (arg === "--out" || arg === "-o") {
      const next = argv[++i];
      if (!next) {
        throw new Error(`${arg} requires a directory path`);
      }
      outDir = next;
    } else if (arg.startsWith("--out=")) {
      outDir = arg.slice("--out=".length);
    } else if (arg === "--families" || arg === "-f") {
      const next = argv[++i];
      if (!next) {
        throw new Error(`${arg} requires a comma-separated list of families`);
      }
      families.push(...next.split(","));
    } else if (arg.startsWith("--families=")) {
      families.push(...arg.slice("--families=".length).split(","));
    } else if (arg === "--base-url") {
      const next = argv[++i];
      if (!next) {
        throw new Error("--base-url requires a URL");
      }
      baseUrl = next;
    } else if (arg.startsWith("--base-url=")) {
      baseUrl = arg.slice("--base-url=".length);
    } else if (arg === "--force") {
      force = true;
    } else if (arg === "--no-verify") {
      verify = false;
    } else {
      throw new Error(`Unknown option: ${arg}`);
    }
  }

  if (!outDir) {
    throw new Error("Missing required option: --out <dir>");
  }
  const result: {
    outDir: string;
    families?: string[];
    baseUrl?: string;
    verify: boolean;
    force: boolean;
  } = { outDir, verify, force };
  if (families.length > 0) {
    result.families = families;
  }
  if (baseUrl !== undefined) {
    result.baseUrl = baseUrl;
  }
  return result;
}

async function main(argv: readonly string[]): Promise<void> {
  if (argv.length === 0 || argv.includes("-h") || argv.includes("--help")) {
    printUsage();
    return;
  }
  if (argv.includes("--list") || argv[0] === "list") {
    for (const family of CATALOG) {
      const targets =
        family.compatibleWith.length > 0
          ? family.compatibleWith.map((t) => t.familyName).join(", ")
          : "Symbol / Wingdings / Webdings";
      console.log(`${family.slug.padEnd(18)} ${family.familyName.padEnd(18)} (${family.files.length} faces) -> ${targets}`);
    }
    return;
  }

  const command = argv[0];
  if (command !== "sync") {
    throw new Error(`Unknown command "${command}". Expected "sync".`);
  }
  const parsed = parseSyncArgs(argv.slice(1));
  const summary = await syncFonts(parsed);
  const mb = (summary.totalBytes / (1024 * 1024)).toFixed(2);
  console.log(
    `Synced ${summary.families} families into ${parsed.outDir} (${summary.downloaded} downloaded, ${summary.skipped} up-to-date, ${mb} MiB verified).`,
  );
}

const isEntrypoint =
  process.argv[1] !== undefined &&
  path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);

if (isEntrypoint) {
  main(process.argv.slice(2)).catch((err: unknown) => {
    console.error(err instanceof Error ? err.message : String(err));
    process.exitCode = 1;
  });
}
