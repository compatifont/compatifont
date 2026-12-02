// @ts-check
/**
 * HTML written by the page templates. Every value put into the `html` template is escaped unless
 * it is already `Html`, so a name or a reason read from a TOML file can never add markup.
 */

export class Html {
  /** @param {string} text markup that is already safe */
  constructor(text) {
    this.text = text;
  }

  toString() {
    return this.text;
  }
}

/** @param {string} text */
export function escapeHtml(text) {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

/**
 * @typedef {Html | string | number | null | undefined | false} Single
 * @typedef {Single | readonly Single[] | readonly (readonly Single[])[]} Part
 */

/**
 * @param {Part} part
 * @returns {string}
 */
function render(part) {
  if (part === null || part === undefined || part === false) {
    return "";
  }
  if (part instanceof Html) {
    return part.text;
  }
  if (Array.isArray(part)) {
    return part.map((inner) => render(inner)).join("");
  }
  return escapeHtml(String(part));
}

/**
 * @param {TemplateStringsArray} strings
 * @param {...Part} parts
 */
export function html(strings, ...parts) {
  let text = strings[0] ?? "";
  parts.forEach((part, index) => {
    text += render(part) + (strings[index + 1] ?? "");
  });
  return new Html(text);
}

/** A number with thousands separators, as the README tables write it. */
export function count(/** @type {number} */ value) {
  return value.toLocaleString("en-US");
}

/** A byte count in kilobytes or megabytes. */
export function size(/** @type {number} */ bytes) {
  if (bytes >= 1024 * 1024) {
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }
  return `${Math.round(bytes / 1024)} KB`;
}

/** "a", "a and b", "a, b and c". */
export function list(/** @type {readonly string[]} */ items) {
  if (items.length <= 1) {
    return items.join("");
  }
  return `${items.slice(0, -1).join(", ")} and ${items.at(-1)}`;
}

/** Wraps a trailing "CF" suffix in `<abbr title="Compatifont">CF</abbr>`. */
export function familyLabel(/** @type {string} */ name) {
  if (name.endsWith(" CF")) {
    return html`${name.slice(0, -3)} <abbr title="Compatifont">CF</abbr>`;
  }
  return html`${name}`;
}
