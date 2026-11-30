import { FAMILIES, type SiteFamily } from "./data.generated.js";
import { formatBytes, loadPreviewFace } from "./loader.js";
import { wireThemeToggle } from "./theme.js";

const PRESETS: readonly { label: string; text: string; dir?: "rtl" | "ltr" }[] = [
  {
    label: "Latin",
    text: "The quick brown fox jumps over the lazy dog. 0123456789 — Identical line breaks and pagination without proprietary font files.",
  },
  {
    label: "Cyrillic",
    text: "Съешь же ещё этих мягких французских булок, да выпей чаю. 0123456789",
  },
  {
    label: "Greek",
    text: "Ξεσκεπάζω την ψυχοφθόρα βδελυγμία. ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ",
  },
  {
    label: "Arabic",
    text: "نص حكيم له سر قاطع وذو شأن عظيم مكتوب على ثوب أخضر ومغلف بجلد أزرق.",
    dir: "rtl",
  },
  {
    label: "Hebrew",
    text: "דג סקרן שט בים מאוכזב ולפתע מצא חברה. 0123456789",
    dir: "rtl",
  },
  {
    label: "Math & Symbols",
    text: "∀x ∈ ℝ, ∑_{n=1}^{∞} 1/n² = π²/6 ≈ 1.644934  →  ✓ ✗ ★ ◆ ● ▲",
  },
];

function replacesSummary(family: SiteFamily): string {
  if (family.targets.length > 0) {
    return [...new Set(family.targets.map((t) => t.familyName))].join(", ");
  }
  return family.symbolTargets.join(", ");
}

function renderCompatibilityTable(): void {
  const tbody = document.getElementById("compat-tbody");
  if (!tbody) {
    return;
  }
  const frag = document.createDocumentFragment();
  for (const family of FAMILIES) {
    const tr = document.createElement("tr");

    const nameTd = document.createElement("td");
    const link = document.createElement("a");
    link.href = `/fonts/${family.slug}/`;
    link.textContent = family.familyName;
    link.style.fontWeight = "600";
    nameTd.appendChild(link);
    const verSpan = document.createElement("div");
    verSpan.className = "muted";
    verSpan.style.fontSize = "0.8rem";
    verSpan.textContent = `v${family.version}`;
    nameTd.appendChild(verSpan);

    const replacesTd = document.createElement("td");
    if (family.targets.length > 0) {
      replacesTd.innerHTML = family.targets
        .map(
          (t) =>
            `<div><strong>${t.familyName}</strong> <span class="muted">${t.version}</span></div>`,
        )
        .join("");
    } else {
      replacesTd.textContent = family.symbolTargets.join(", ");
    }

    const facesTd = document.createElement("td");
    facesTd.textContent = `${family.faces.length} (${formatBytes(family.totalBytes)})`;

    const widthsTd = document.createElement("td");
    if (family.targets.length > 0) {
      const first = family.targets[0]!;
      widthsTd.textContent =
        first.compared !== null && first.differing === 0
          ? `Equal in all ${first.compared.toLocaleString("en-US")} places`
          : first.compared !== null
            ? `${first.differing} differing of ${first.compared.toLocaleString("en-US")}`
            : "Verified";
    } else {
      widthsTd.textContent = "Unicode symbol character map";
    }

    const levelTd = document.createElement("td");
    const badge = document.createElement("span");
    const level = family.targets[0]?.level ?? "symbol map";
    badge.className = level === "symbol map" ? "badge badge-map" : "badge";
    badge.textContent = level;
    levelTd.appendChild(badge);

    const licTd = document.createElement("td");
    licTd.textContent = family.spdxLicense;

    tr.append(nameTd, replacesTd, facesTd, widthsTd, levelTd, licTd);
    frag.appendChild(tr);
  }
  tbody.replaceChildren(frag);
}

function renderGallery(): void {
  const host = document.getElementById("family-gallery");
  if (!host) {
    return;
  }
  const frag = document.createDocumentFragment();
  for (const family of FAMILIES) {
    const card = document.createElement("a");
    card.className = "family-card";
    card.href = `/fonts/${family.slug}/`;

    const coverWrap = document.createElement("div");
    coverWrap.className = "family-card-cover";
    const img = document.createElement("img");
    img.src = `/covers/${family.slug}.svg`;
    img.alt = `${family.familyName} specimen`;
    img.loading = "lazy";
    coverWrap.appendChild(img);

    const body = document.createElement("div");
    body.className = "family-card-body";
    const title = document.createElement("div");
    title.className = "family-card-title";
    const h = document.createElement("span");
    h.textContent = family.familyName;
    const count = document.createElement("span");
    count.className = "muted";
    count.style.fontSize = "0.82rem";
    count.textContent = `${family.faces.length} ${family.faces.length === 1 ? "face" : "faces"}`;
    title.append(h, count);

    const sub = document.createElement("div");
    sub.className = "muted";
    sub.style.fontSize = "0.88rem";
    sub.textContent = `Replaces ${replacesSummary(family)}`;

    body.append(title, sub);
    card.append(coverWrap, body);
    frag.appendChild(card);
  }
  host.replaceChildren(frag);
}

function wireTester(): void {
  const familySelect = document.getElementById("tester-family") as HTMLSelectElement | null;
  const faceSelect = document.getElementById("tester-face") as HTMLSelectElement | null;
  const sizeInput = document.getElementById("tester-size") as HTMLInputElement | null;
  const sizeOut = document.getElementById("tester-size-out");
  const lhInput = document.getElementById("tester-lh") as HTMLInputElement | null;
  const lhOut = document.getElementById("tester-lh-out");
  const specimen = document.getElementById("tester-specimen");
  const status = document.getElementById("tester-status");
  const summary = document.getElementById("tester-summary");
  const familyLink = document.getElementById("tester-family-link") as HTMLAnchorElement | null;
  const presetsHost = document.getElementById("tester-presets");

  if (!familySelect || !faceSelect || !sizeInput || !lhInput || !specimen) {
    return;
  }

  for (const family of FAMILIES) {
    const opt = document.createElement("option");
    opt.value = family.slug;
    opt.textContent = `${family.familyName} (${replacesSummary(family)})`;
    familySelect.appendChild(opt);
  }
  const defaultFamily = FAMILIES.find((f) => f.slug === "celeborn-cf") ?? FAMILIES[0];
  if (defaultFamily) {
    familySelect.value = defaultFamily.slug;
  }

  let activeRequest = 0;

  const populateFaces = (family: SiteFamily): void => {
    faceSelect.replaceChildren();
    family.faces.forEach((face, idx) => {
      const opt = document.createElement("option");
      opt.value = String(idx);
      opt.textContent = `${face.subfamilyName} (${face.weight}${face.style === "italic" ? " italic" : ""})`;
      faceSelect.appendChild(opt);
    });
  };

  const applySelection = async (): Promise<void> => {
    const family = FAMILIES.find((f) => f.slug === familySelect.value) ?? FAMILIES[0];
    if (!family) {
      return;
    }
    const faceIdx = Number(faceSelect.value) || 0;
    const face = family.faces[faceIdx] ?? family.faces[0];
    if (!face) {
      return;
    }
    if (familyLink) {
      familyLink.href = `/fonts/${family.slug}/`;
    }
    if (summary) {
      summary.textContent = `${face.filename} · ${formatBytes(face.bytes)} · SHA-256 ${face.sha256.slice(0, 12)}…`;
    }

    const reqId = ++activeRequest;
    if (status) {
      status.textContent = `Loading ${face.filename}…`;
    }
    try {
      const cssName = await loadPreviewFace(family, face);
      if (reqId !== activeRequest) {
        return;
      }
      specimen.style.fontFamily = `"${cssName}", var(--sans)`;
      specimen.style.fontWeight = String(face.weight);
      specimen.style.fontStyle = face.style;
      if (status) {
        status.textContent = `Loaded ${family.familyName} ${face.subfamilyName}`;
      }
    } catch {
      if (reqId === activeRequest && status) {
        status.textContent = "Preview font unavailable offline";
      }
    }
  };

  familySelect.addEventListener("change", () => {
    const family = FAMILIES.find((f) => f.slug === familySelect.value) ?? FAMILIES[0];
    if (family) {
      populateFaces(family);
      void applySelection();
    }
  });
  faceSelect.addEventListener("change", () => {
    void applySelection();
  });

  const syncSizing = (): void => {
    specimen.style.fontSize = `${sizeInput.value}px`;
    specimen.style.lineHeight = lhInput.value;
    if (sizeOut) {
      sizeOut.textContent = `${sizeInput.value}px`;
    }
    if (lhOut) {
      lhOut.textContent = lhInput.value;
    }
  };
  sizeInput.addEventListener("input", syncSizing);
  lhInput.addEventListener("input", syncSizing);

  if (presetsHost) {
    PRESETS.forEach((preset, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "preset-btn";
      btn.textContent = preset.label;
      btn.setAttribute("aria-pressed", idx === 0 ? "true" : "false");
      btn.addEventListener("click", () => {
        specimen.textContent = preset.text;
        specimen.dir = preset.dir ?? "ltr";
        for (const sibling of presetsHost.querySelectorAll("button")) {
          sibling.setAttribute("aria-pressed", sibling === btn ? "true" : "false");
        }
      });
      presetsHost.appendChild(btn);
    });
  }

  if (defaultFamily) {
    populateFaces(defaultFamily);
  }
  syncSizing();
  void applySelection();
}

function wireInstallTabs(): void {
  const tabs = Array.from(document.querySelectorAll<HTMLButtonElement>('[role="tab"]'));
  for (const tab of tabs) {
    tab.addEventListener("click", () => {
      const targetId = tab.getAttribute("aria-controls");
      for (const t of tabs) {
        const selected = t === tab;
        t.setAttribute("aria-selected", selected ? "true" : "false");
        const panelId = t.getAttribute("aria-controls");
        const panel = panelId ? document.getElementById(panelId) : null;
        if (panel) {
          panel.hidden = panelId !== targetId;
        }
      }
    });
  }

  for (const btn of document.querySelectorAll<HTMLButtonElement>("[data-copy-target]")) {
    btn.addEventListener("click", async () => {
      const targetId = btn.dataset.copyTarget;
      const code = targetId ? document.getElementById(targetId) : null;
      if (!code?.textContent) {
        return;
      }
      try {
        await navigator.clipboard.writeText(code.textContent);
        btn.textContent = "Copied";
        window.setTimeout(() => {
          btn.textContent = "Copy";
        }, 1400);
      } catch {
        btn.textContent = "Copy failed";
      }
    });
  }
}

wireThemeToggle(document.getElementById("theme-toggle") as HTMLButtonElement | null);
renderCompatibilityTable();
renderGallery();
wireTester();
wireInstallTabs();
