// @ts-check
/**
 * The few Markdown forms that the fonts' README.md files use in their sections: paragraphs, lists
 * whose items run on over indented lines, `code` and [links](target). A link into the font's
 * folder becomes a link to that file on GitHub.
 */
import { Html, escapeHtml } from "./html.mjs";

/** The text of the section `## <title>` of a README, without its heading. */
export function section(/** @type {string} */ markdown, /** @type {string} */ title) {
  const lines = markdown.split(/\r?\n/);
  const start = lines.findIndex((line) => line.trim() === `## ${title}`);
  if (start < 0) {
    return "";
  }
  const end = lines.findIndex((line, index) => index > start && line.startsWith("## "));
  return lines.slice(start + 1, end < 0 ? undefined : end).join("\n");
}

/**
 * @param {string} text one paragraph or list item, already joined to one line
 * @param {string} folderUrl where relative link targets live
 */
function inline(text, folderUrl) {
  let out = "";
  const pattern = /\[`?([^\]`]+)`?\]\(([^)]+)\)|`([^`]+)`/g;
  let last = 0;
  for (const match of text.matchAll(pattern)) {
    out += escapeHtml(text.slice(last, match.index));
    const [whole, label, target, code] = match;
    if (code !== undefined) {
      out += `<code>${escapeHtml(code)}</code>`;
    } else if (label !== undefined && target !== undefined) {
      const href = /^[a-z]+:/.test(target) ? target : `${folderUrl}/${target}`;
      const isCode = whole.startsWith("[`");
      const body = isCode ? `<code>${escapeHtml(label)}</code>` : escapeHtml(label);
      out += `<a href="${escapeHtml(href)}">${body}</a>`;
    }
    last = (match.index ?? 0) + whole.length;
  }
  return out + escapeHtml(text.slice(last));
}

/**
 * @param {string} markdown
 * @param {string} folderUrl
 */
export function markdownToHtml(markdown, folderUrl) {
  /** @type {string[]} */
  const blocks = [];
  /** @type {string[] | null} */
  let items = null;
  /** @type {string[]} */
  let paragraph = [];

  const flushParagraph = () => {
    if (paragraph.length > 0) {
      blocks.push(`<p>${inline(paragraph.join(" "), folderUrl)}</p>`);
      paragraph = [];
    }
  };
  const flushList = () => {
    if (items) {
      blocks.push(`<ul>${items.map((item) => `<li>${inline(item, folderUrl)}</li>`).join("")}</ul>`);
      items = null;
    }
  };

  for (const line of markdown.split(/\r?\n/)) {
    if (line.trim() === "") {
      flushParagraph();
      flushList();
    } else if (line.startsWith("- ")) {
      flushParagraph();
      items ??= [];
      items.push(line.slice(2).trim());
    } else if (items && line.startsWith("  ")) {
      items[items.length - 1] += ` ${line.trim()}`;
    } else {
      flushList();
      paragraph.push(line.trim());
    }
  }
  flushParagraph();
  flushList();
  return new Html(blocks.join("\n"));
}
