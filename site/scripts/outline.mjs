// @ts-check
/**
 * Draws a line of text in one font file as an inline SVG: shaped with HarfBuzz, each glyph's
 * outline placed where the shaping puts it, so the page shows the font's own letters without
 * loading the font. The SVG's em box is the same for every font (EM_TOP above the baseline,
 * EM_BOTTOM below), so two names drawn at one CSS font size stand at one size.
 */
import { readFileSync } from "node:fs";
import * as hb from "harfbuzzjs";
import { Html, escapeHtml } from "./html.mjs";

const EM_TOP = 0.95;
const EM_BOTTOM = 0.3;
const PAIR = /(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)/g;

export class OutlineFont {
  /** @param {string} path a .ttf file */
  constructor(path) {
    const bytes = readFileSync(path);
    const face = new hb.Face(new hb.Blob(new Uint8Array(bytes)));
    this.font = new hb.Font(face);
    this.upem = face.upem;
    this.characters = new Set(face.collectUnicodes());
  }

  /** Whether the font maps every character of `text` other than spaces. */
  maps(/** @type {string} */ text) {
    return [...text].every((character) => /\s/u.test(character) || this.characters.has(character.codePointAt(0) ?? 0));
  }

  /** The characters of `text` that the font maps, in their order, spaces kept. */
  mapped(/** @type {string} */ text) {
    return [...text].filter((character) => this.maps(character)).join("");
  }

  /** `count` of the font's symbols (categories Sm and So), at even steps through them. */
  symbols(/** @type {number} */ count) {
    const found = [...this.characters]
      .sort((a, b) => a - b)
      .map((code) => String.fromCodePoint(code))
      .filter((character) => /^[\p{Sm}\p{So}]$/u.test(character));
    if (found.length <= count) {
      return found;
    }
    return Array.from({ length: count }, (_, index) => found[Math.floor((index * found.length) / count)] ?? "");
  }

  /**
   * The SVG path of `text` in font units, y down, the first glyph's origin at 0, and its advance.
   * Kerning and ligatures follow the font's default features, as a browser sets them.
   * @param {string} text
   */
  path(text) {
    const buffer = new hb.Buffer();
    buffer.addText(text);
    buffer.guessSegmentProperties();
    hb.shape(this.font, buffer);
    let x = 0;
    let d = "";
    const infos = buffer.getGlyphInfos();
    const positions = buffer.getGlyphPositions();
    infos.forEach((info, index) => {
      const position = positions[index];
      if (!position) {
        return;
      }
      const dx = x + position.xOffset;
      const dy = position.yOffset;
      d += this.font
        .glyphToPath(info.codepoint)
        .replace(PAIR, (_, px, py) => `${Math.round(Number(px) + dx)},${Math.round(-(Number(py) + dy))}`);
      x += position.xAdvance;
    });
    return { d, advance: x };
  }

  /**
   * `text` as an inline SVG one em high per CSS `font-size`, hidden from assistive technology:
   * the caller writes the text beside it for readers. Its width in em is also the custom property
   * `--em`, from which the stylesheet makes a line too long for its box smaller.
   * @param {string} text
   * @param {string} [className]
   */
  svg(text, className = "outline") {
    const { d, advance } = this.path(text);
    const top = Math.round(EM_TOP * this.upem);
    const height = Math.round((EM_TOP + EM_BOTTOM) * this.upem);
    const width = (advance / this.upem).toFixed(3);
    return new Html(
      `<svg class="${escapeHtml(className)}" viewBox="0 ${-top} ${advance} ${height}" style="--em: ${width}" ` +
        `width="${width}em" height="${EM_TOP + EM_BOTTOM}em" overflow="visible" aria-hidden="true" focusable="false">` +
        `<path d="${d}"/></svg>`,
    );
  }
}
