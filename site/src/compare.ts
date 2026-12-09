/**
 * The comparison: one text set in a Compatifont font, loaded from the CDN, and in the font that
 * it replaces, when this computer has it, with the width of every line in both.
 */
import { type CatalogFace, type CatalogFont, FONTS } from "./catalog.generated";
import { loadFace, loadLocalFace } from "./faces";

interface Sample {
  readonly label: string;
  /** The ISO 15924 script whose characters the sample needs, or null for any font. */
  readonly script: string | null;
  readonly text: string;
}

/** Article 1 of the Universal Declaration of Human Rights, and a line of figures and signs. */
const SAMPLES: readonly Sample[] = [
  {
    label: "English",
    script: "Latn",
    text: "All human beings are born free and equal in dignity and rights. They are endowed with reason and conscience and should act towards one another in a spirit of brotherhood.",
  },
  {
    label: "Greek",
    script: "Grek",
    text: "Όλοι οι άνθρωποι γεννιούνται ελεύθεροι και ίσοι στην αξιοπρέπεια και τα δικαιώματα. Είναι προικισμένοι με λογική και συνείδηση, και οφείλουν να συμπεριφέρονται μεταξύ τους με πνεύμα αδελφοσύνης.",
  },
  {
    label: "Russian",
    script: "Cyrl",
    text: "Все люди рождаются свободными и равными в своем достоинстве и правах. Они наделены разумом и совестью и должны поступать в отношении друг друга в духе братства.",
  },
  {
    label: "Hebrew",
    script: "Hebr",
    text: "כל בני האדם נולדו בני חורין ושווים בערכם ובזכויותיהם. כולם חוננו בתבונה ובמצפון, לפיכך חובה עליהם לנהוג איש ברעהו ברוח של אחווה.",
  },
  {
    label: "Arabic",
    script: "Arab",
    text: "يولد جميع الناس أحرارًا متساوين في الكرامة والحقوق. وقد وهبوا عقلاً وضميرًا وعليهم أن يعامل بعضهم بعضًا بروح الإخاء.",
  },
  {
    label: "Japanese",
    script: "Hira",
    text: "すべての人間は、生れながらにして自由であり、かつ、尊厳と権利とについて平等である。人間は、理性と良心とを授けられており、互いに同胞の精神をもって行動しなければならない。",
  },
  {
    label: "Chinese (Simplified)",
    script: "Hani",
    text: "人人生而自由，在尊严和权利上一律平等。他们赋有理性和良心，并应以兄弟关系的精神相对待。",
  },
  {
    label: "Chinese (Traditional)",
    script: "Hani",
    text: "人人生而自由，在尊嚴和權利上一律平等。他們賦有理性和良心，並應以兄弟關係的精神相對待。",
  },
  {
    label: "Korean",
    script: "Hang",
    text: "모든 인간은 태어날 때부터 자유로우며 그 존엄과 권리에 있어 동등하다. 인간은 천부적으로 이성과 양심을 부여받았으며 서로 형제애의 정신으로 행동하여야 한다.",
  },
  {
    label: "Figures and signs",
    script: null,
    text: "0123456789 ½ ¼ ¾ % ‰ € £ $ ¥ § ¶ † ‡ © ® & @ # * ( ) [ ] { } / “ ” ‘ ’ « » – — …",
  },
];

function preferredSampleLabel(font: CatalogFont): string | null {
  if (font.slug.includes("-jp-")) {
    return "Japanese";
  }
  if (font.slug.includes("-kr-")) {
    return "Korean";
  }
  if (font.slug.includes("-tc-")) {
    return "Chinese (Traditional)";
  }
  if (font.slug.includes("-sc-")) {
    return "Chinese (Simplified)";
  }
  return null;
}

const DEFAULT_SLUG = "arimo-cf";
const DEFAULT_SIZE_PX = 28;
const SAME_PX = 0.005;

type Attributes = Record<string, string | number | boolean>;

function element<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  attributes: Attributes = {},
  ...children: (Node | string)[]
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (value === true) {
      node.setAttribute(name, "");
    } else if (value !== false) {
      node.setAttribute(name, String(value));
    }
  }
  node.append(...children);
  return node;
}

function option(value: string, label: string): HTMLOptionElement {
  return element("option", { value }, label);
}

/** The width of each line of a paragraph, in CSS pixels, from its characters' boxes. */
function lineWidths(paragraph: HTMLElement): number[] {
  const lines: { top: number; bottom: number; left: number; right: number }[] = [];
  const range = document.createRange();
  const walker = document.createTreeWalker(paragraph, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.textContent ?? "";
    let index = 0;
    for (const character of text) {
      const end = index + character.length;
      if (!/\s/u.test(character)) {
        range.setStart(node, index);
        range.setEnd(node, end);
        const box = range.getBoundingClientRect();
        const last = lines.at(-1);
        if (last && box.top < last.bottom - box.height / 2) {
          last.left = Math.min(last.left, box.left);
          last.right = Math.max(last.right, box.right);
        } else if (box.width > 0 || box.height > 0) {
          lines.push({ top: box.top, bottom: box.bottom, left: box.left, right: box.right });
        }
      }
      index = end;
    }
  }
  return lines.map((line) => line.right - line.left);
}

function pixels(value: number): string {
  return `${value.toFixed(2)} px`;
}

interface Proof {
  readonly own: HTMLParagraphElement;
  readonly matched: HTMLParagraphElement;
  readonly ownLabel: HTMLElement;
  readonly matchedLabel: HTMLElement;
}

export function mountComparison(host: HTMLElement): void {
  const fixedSlug = host.dataset.slug;
  const fonts = FONTS.filter((font) => font.matched !== null);
  const initial = fonts.find((font) => font.slug === (fixedSlug ?? DEFAULT_SLUG)) ?? fonts[0];
  if (!initial) {
    return;
  }
  let font: CatalogFont = initial;
  let request = 0;

  const fontSelect = element("select", { name: "font" });
  for (const candidate of fonts) {
    fontSelect.append(option(candidate.slug, `${candidate.familyName}, for ${candidate.matched}`));
  }
  fontSelect.value = font.slug;
  const styleSelect = element("select", { name: "style" });
  const sampleSelect = element("select", { name: "sample" });
  const sizeOutput = element("output", {}, `${DEFAULT_SIZE_PX} px`);
  const sizeInput = element("input", { type: "range", name: "size", min: 12, max: 72, value: DEFAULT_SIZE_PX });
  const viewSelect = element("select", { name: "view" }, option("overlay", "Overlay"), option("stacked", "One above the other"));
  const features = element("input", { type: "checkbox", name: "features" });
  const textArea = element("textarea", { name: "text", rows: 3, spellcheck: "false", maxlength: 1000 });
  const status = element("p", { class: "compare-status", role: "status" });

  const field = (label: (Node | string)[], control: HTMLElement) =>
    element("label", { class: "field" }, element("span", {}, ...label), control);

  const fields = element(
    "div",
    { class: "compare-fields" },
    ...(fixedSlug ? [] : [field(["Font"], fontSelect)]),
    field(["Style"], styleSelect),
    field(["Sample"], sampleSelect),
    field(["Size ", sizeOutput], sizeInput),
    field(["View"], viewSelect),
    element("label", { class: "check" }, features, "Kerning and ligatures"),
  );
  const textField = element("label", { class: "field compare-text" }, element("span", {}, "Text"), textArea);
  const proofHost = element("div", { class: "proof" });
  const measures = element("div", { class: "measures" });
  host.replaceChildren(element("div", { class: "compare-controls" }, fields, textField, status), proofHost, measures);

  const fillChoices = (resetSample = false): void => {
    styleSelect.replaceChildren(...font.faces.map((face, index) => option(String(index), face.subfamilyName)));
    const samples = SAMPLES.filter((sample) => sample.script === null || font.scripts.includes(sample.script));
    const chosen = resetSample ? undefined : sampleSelect.selectedOptions[0]?.textContent;
    sampleSelect.replaceChildren(...samples.map((sample) => option(sample.label, sample.label)));
    const preferred = preferredSampleLabel(font);
    const keep =
      samples.find((sample) => sample.label === chosen) ??
      (preferred ? samples.find((sample) => sample.label === preferred) : undefined) ??
      samples[0];
    sampleSelect.value = keep?.label ?? "";
    if (keep && (chosen !== keep.label || textArea.value === "")) {
      textArea.value = keep.text;
    }
  };

  const buildProof = (): Proof => {
    const own = element("p", { dir: "auto", class: "own" });
    const matched = element("p", { dir: "auto", class: "matched", "aria-hidden": "true" });
    const ownLabel = element("div", {});
    const matchedLabel = element("div", {});
    if (viewSelect.value === "overlay") {
      proofHost.replaceChildren(
        element(
          "div",
          { class: "proof-row" },
          element("div", { class: "proof-label" }, ownLabel, matchedLabel),
          element("div", { class: "proof-text overlay" }, own, matched),
        ),
      );
    } else {
      proofHost.replaceChildren(
        element("div", { class: "proof-row" }, element("div", { class: "proof-label" }, ownLabel), element("div", { class: "proof-text" }, own)),
        element("div", { class: "proof-row" }, element("div", { class: "proof-label" }, matchedLabel), element("div", { class: "proof-text" }, matched)),
      );
    }
    return { own, matched, ownLabel, matchedLabel };
  };

  const label = (target: HTMLElement, swatch: string, name: string, note: string): void => {
    target.replaceChildren(element("b", {}, element("span", { class: `swatch ${swatch}` }), name), element("span", {}, note));
  };

  const measure = (proof: Proof, matchedName: string | null): void => {
    const ownLines = lineWidths(proof.own);
    if (!matchedName) {
      measures.replaceChildren();
      return;
    }
    const matchedLines = lineWidths(proof.matched);
    const rows = ownLines.map((width, index) => {
      const other = matchedLines[index];
      const difference = other === undefined ? null : width - other;
      return element(
        "tr",
        {},
        element("th", { scope: "row" }, String(index + 1)),
        element("td", {}, pixels(width)),
        element("td", {}, other === undefined ? "" : pixels(other)),
        element("td", { class: difference !== null && Math.abs(difference) >= SAME_PX ? "differs" : "" }, difference === null ? "" : pixels(Math.abs(difference))),
      );
    });
    measures.replaceChildren(
      element(
        "table",
        {},
        element("caption", {}, `Width of each line at ${sizeInput.value} px`),
        element(
          "thead",
          {},
          element("tr", {}, element("th", { scope: "col" }, "Line"), element("th", { scope: "col" }, font.familyName), element("th", { scope: "col" }, matchedName), element("th", { scope: "col" }, "Difference")),
        ),
        element("tbody", {}, ...rows),
      ),
    );
    if (ownLines.length !== matchedLines.length) {
      status.textContent = `${font.familyName} breaks the text into ${ownLines.length} lines and ${matchedName} into ${matchedLines.length}.`;
      return;
    }
    const differences = ownLines.map((width, index) => Math.abs(width - (matchedLines[index] ?? 0)));
    const largest = Math.max(...differences);
    status.textContent =
      largest < SAME_PX
        ? `Both fonts break the text into ${ownLines.length} lines, and each line has the same width in both.`
        : `Both fonts break the text into ${ownLines.length} lines. The largest difference is ${pixels(largest)}, in line ${differences.indexOf(largest) + 1}.`;
  };

  const render = async (): Promise<void> => {
    const id = ++request;
    const face: CatalogFace | undefined = font.faces[Number(styleSelect.value)] ?? font.faces[0];
    if (!face || !font.matched) {
      return;
    }
    const proof = buildProof();
    const text = textArea.value;
    for (const paragraph of [proof.own, proof.matched]) {
      paragraph.textContent = text;
      paragraph.style.fontSize = `${sizeInput.value}px`;
      paragraph.style.fontWeight = String(face.weight);
      paragraph.style.fontStyle = face.style;
      paragraph.style.fontKerning = features.checked ? "normal" : "none";
      paragraph.style.fontVariantLigatures = features.checked ? "normal" : "none";
    }
    proof.matched.hidden = true;
    const subfamily = face.matchedSubfamily ?? face.subfamilyName;
    label(proof.ownLabel, "swatch-own", `${font.familyName} ${face.subfamilyName}`, "from cdn.compatifont.com");
    proof.matchedLabel.replaceChildren();
    status.textContent = `Loading ${font.familyName} ${face.subfamilyName}…`;

    const [own, matched] = await Promise.allSettled([loadFace(font, face), loadLocalFace(font.matched, subfamily, face)]);
    if (id !== request) {
      return;
    }
    if (own.status === "rejected") {
      status.textContent = `${font.familyName} ${face.subfamilyName} could not be loaded from cdn.compatifont.com.`;
      measures.replaceChildren();
      return;
    }
    proof.own.style.fontFamily = `"${own.value}"`;
    const matchedName = matched.status === "fulfilled" ? `${font.matched} ${subfamily}` : null;
    if (matched.status === "fulfilled") {
      proof.matched.style.fontFamily = `"${matched.value}"`;
      proof.matched.hidden = false;
      const checked = font.matchedVersion ? ` (the check measured ${font.matchedVersion})` : "";
      label(proof.matchedLabel, "swatch-matched", `${font.matched} ${subfamily}`, `from this computer${checked}`);
    } else {
      status.textContent = `${font.matched} is not installed on this computer, so only ${font.familyName} is drawn.`;
    }
    requestAnimationFrame(() => {
      if (id === request) {
        measure(proof, matchedName);
      }
    });
  };

  let activated = false;
  const activate = (): void => {
    if (activated) {
      return;
    }
    activated = true;
    void render();
  };

  let pending = 0;
  const rerender = (): void => {
    activated = true;
    cancelAnimationFrame(pending);
    pending = requestAnimationFrame(() => void render());
  };

  fontSelect.addEventListener("change", () => {
    font = fonts.find((candidate) => candidate.slug === fontSelect.value) ?? font;
    fillChoices(true);
    rerender();
  });
  sampleSelect.addEventListener("change", () => {
    textArea.value = SAMPLES.find((sample) => sample.label === sampleSelect.value)?.text ?? textArea.value;
    rerender();
  });
  sizeInput.addEventListener("input", () => {
    sizeOutput.textContent = `${sizeInput.value} px`;
    rerender();
  });
  for (const control of [styleSelect, viewSelect, features]) {
    control.addEventListener("change", rerender);
  }
  textArea.addEventListener("input", rerender);
  host.addEventListener("focusin", activate, { once: true });
  host.addEventListener("pointerdown", activate, { once: true });
  let width = proofHost.clientWidth;
  new ResizeObserver(() => {
    if (proofHost.clientWidth !== width) {
      width = proofHost.clientWidth;
      if (activated) {
        rerender();
      }
    }
  }).observe(proofHost);

  fillChoices();
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          observer.disconnect();
          activate();
        }
      },
      { rootMargin: "200px 0px" },
    );
    observer.observe(host);
  } else {
    activate();
  }
}
