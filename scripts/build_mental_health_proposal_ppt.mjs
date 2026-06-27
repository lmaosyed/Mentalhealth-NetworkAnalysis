import fs from "node:fs/promises";
import path from "node:path";
import os from "node:os";
import { spawnSync } from "node:child_process";

import {
  ensureArtifactToolWorkspace,
  importArtifactTool,
  saveBlobToFile,
} from "/Users/syed/.codex/plugins/cache/openai-primary-runtime/presentations/26.614.11602/skills/presentations/scripts/artifact_tool_utils.mjs";

const SKILL_DIR =
  "/Users/syed/.codex/plugins/cache/openai-primary-runtime/presentations/26.614.11602/skills/presentations";
const CONTACT_SHEET_SCRIPT = path.join(SKILL_DIR, "scripts", "make_contact_sheet.py");
const PYTHON_BIN =
  "/Users/syed/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3";

const SLIDE_SIZE = { width: 1280, height: 720 };
const PAGE = { left: 72, top: 62, width: 1136, height: 596 };
const NO_LINE = { style: "solid", fill: "none", width: 0 };
const DARK_BG = "linear(135deg, #08131b 0%, #12324a 58%, #0a1b28 100%)";
const LIGHT_BG = "linear(180deg, #f5efe6 0%, #fbfaf7 100%)";

const COLORS = {
  ink: "#0f2232",
  inkSoft: "#345064",
  slate: "#6e8596",
  line: "#d7ccbf",
  lightSurface: "#ffffff",
  lightSoft: "#ede2d3",
  lightMuted: "#f7f1e8",
  darkSurface: "#102536",
  darkSurface2: "#173247",
  darkLine: "#3d6279",
  darkText: "#edf4fa",
  darkMuted: "#a8bfce",
  mint: "#76e6b3",
  aqua: "#78c8ff",
  amber: "#ffbf69",
  coral: "#ff7a59",
  redSoft: "#f7c2b5",
  greenSoft: "#d8f4e8",
  blueSoft: "#d4ebff",
};

const FONTS = {
  title: "Aptos Display",
  body: "Aptos",
  mono: "Aptos Mono",
};

const PROJECT_TITLE =
  "Mental Health Risk Detection using Web Content Mining and Social Network Analysis";

function timestampSlug() {
  const now = new Date();
  const pad = (value) => String(value).padStart(2, "0");
  return [
    now.getFullYear(),
    pad(now.getMonth() + 1),
    pad(now.getDate()),
    "-",
    pad(now.getHours()),
    pad(now.getMinutes()),
    pad(now.getSeconds()),
  ].join("");
}

function parseArgs(argv) {
  const parsed = {};
  for (let index = 0; index < argv.length; index += 1) {
    const part = argv[index];
    if (!part.startsWith("--")) {
      continue;
    }
    const key = part.slice(2);
    const next = argv[index + 1];
    if (!next || next.startsWith("--")) {
      parsed[key] = true;
      continue;
    }
    parsed[key] = next;
    index += 1;
  }
  return parsed;
}

function makeParagraphs(items) {
  return items.map((item) => ({
    bulletCharacter: "•",
    marginLeft: 20,
    indent: -10,
    spaceAfter: 6,
    runs: [item],
  }));
}

function panel(slide, options) {
  return slide.shapes.add({
    geometry: options.geometry || "roundRect",
    name: options.name,
    position: {
      left: options.left,
      top: options.top,
      width: options.width,
      height: options.height,
    },
    fill: options.fill ?? COLORS.lightSurface,
    line: options.line ?? { style: "solid", fill: COLORS.line, width: 1 },
    borderRadius: options.borderRadius ?? "rounded-2xl",
    shadow: options.shadow,
  });
}

function ellipse(slide, options) {
  return slide.shapes.add({
    geometry: "ellipse",
    name: options.name,
    position: {
      left: options.left,
      top: options.top,
      width: options.width,
      height: options.height,
    },
    fill: options.fill ?? COLORS.lightSurface,
    line: options.line ?? { style: "solid", fill: COLORS.line, width: 1 },
  });
}

function lineRect(slide, { left, top, width, height = 2, fill, name }) {
  return slide.shapes.add({
    geometry: "rect",
    name,
    position: { left, top, width, height },
    fill,
    line: NO_LINE,
  });
}

function textBox(slide, options) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    name: options.name,
    position: {
      left: options.left,
      top: options.top,
      width: options.width,
      height: options.height,
    },
    fill: options.fill ?? "none",
    line: options.line ?? NO_LINE,
  });
  shape.text = options.text ?? "";
  shape.text.style = {
    fontSize: options.fontSize ?? 18,
    bold: options.bold ?? false,
    italic: options.italic ?? false,
    color: options.color ?? COLORS.ink,
    typeface: options.typeface ?? FONTS.body,
    alignment: options.align ?? "left",
    verticalAlignment: options.valign ?? "top",
    lineSpacing: options.lineSpacing ?? 1.04,
    wrap: options.wrap ?? "square",
    autoFit: options.autoFit ?? "none",
    insets: options.insets ?? { top: 0, right: 0, bottom: 0, left: 0 },
  };
  return shape;
}

function bulletBox(slide, options) {
  const shape = textBox(slide, {
    ...options,
    text: makeParagraphs(options.items),
  });
  return shape;
}

function kicker(slide, text, left, top, dark = false, accent = COLORS.mint) {
  lineRect(slide, {
    left,
    top: top + 9,
    width: 34,
    height: 2,
    fill: accent,
    name: `${text}-kicker-line`,
  });
  textBox(slide, {
    left: left + 48,
    top,
    width: 250,
    height: 20,
    text: text.toUpperCase(),
    fontSize: 12,
    bold: true,
    typeface: FONTS.mono,
    color: dark ? COLORS.darkMuted : COLORS.inkSoft,
    lineSpacing: 1,
    name: `${text}-kicker-text`,
  });
}

function footer(slide, pageNumber, totalSlides, note, dark = false) {
  lineRect(slide, {
    left: PAGE.left,
    top: 676,
    width: 1030,
    height: 1,
    fill: dark ? COLORS.darkLine : COLORS.line,
    name: `footer-rule-${pageNumber}`,
  });
  textBox(slide, {
    left: PAGE.left,
    top: 684,
    width: 860,
    height: 18,
    text: note,
    fontSize: 10,
    typeface: FONTS.mono,
    color: dark ? COLORS.darkMuted : COLORS.slate,
    name: `footer-note-${pageNumber}`,
  });
  panel(slide, {
    left: 1136,
    top: 678,
    width: 72,
    height: 28,
    fill: dark ? COLORS.darkSurface2 : COLORS.lightSoft,
    line: { style: "solid", fill: dark ? COLORS.darkLine : COLORS.line, width: 1 },
    borderRadius: "rounded-xl",
    name: `footer-page-pill-${pageNumber}`,
  });
  textBox(slide, {
    left: 1136,
    top: 684,
    width: 72,
    height: 16,
    text: `${String(pageNumber).padStart(2, "0")} / ${String(totalSlides).padStart(2, "0")}`,
    fontSize: 10,
    bold: true,
    align: "center",
    typeface: FONTS.mono,
    color: dark ? COLORS.darkText : COLORS.ink,
    name: `footer-page-text-${pageNumber}`,
  });
}

function addTitleBlock(slide, options) {
  kicker(slide, options.kicker, options.left, options.top, options.dark, options.accent);
  textBox(slide, {
    left: options.left,
    top: options.top + 38,
    width: options.width,
    height: options.height,
    text: options.title,
    fontSize: options.fontSize ?? 34,
    bold: true,
    typeface: FONTS.title,
    color: options.dark ? COLORS.darkText : COLORS.ink,
    lineSpacing: options.lineSpacing ?? 0.98,
    name: options.name || `${options.kicker}-title`,
  });
  if (options.subtitle) {
    textBox(slide, {
      left: options.left,
      top: options.top + (options.subtitleTopOffset ?? 150),
      width: options.width,
      height: options.subtitleHeight ?? 72,
      text: options.subtitle,
      fontSize: options.subtitleSize ?? 18,
      typeface: FONTS.body,
      color: options.dark ? COLORS.darkMuted : COLORS.inkSoft,
      lineSpacing: 1.16,
      name: `${options.kicker}-subtitle`,
    });
  }
}

function addChip(slide, { left, top, width, text, fill, line, color, dark }) {
  panel(slide, {
    left,
    top,
    width,
    height: 30,
    fill: fill ?? (dark ? COLORS.darkSurface2 : COLORS.lightSoft),
    line:
      line ??
      ({
        style: "solid",
        fill: dark ? COLORS.darkLine : COLORS.line,
        width: 1,
      }),
    borderRadius: "rounded-xl",
    name: `chip-${text}`,
  });
  textBox(slide, {
    left,
    top: top + 7,
    width,
    height: 16,
    text,
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    align: "center",
    color: color ?? (dark ? COLORS.darkText : COLORS.ink),
    name: `chip-text-${text}`,
  });
}

function addMetricTile(slide, options) {
  panel(slide, {
    left: options.left,
    top: options.top,
    width: options.width,
    height: options.height,
    fill: options.fill,
    line: options.line,
    borderRadius: "rounded-2xl",
    shadow: options.shadow,
    name: options.name,
  });
  textBox(slide, {
    left: options.left + 18,
    top: options.top + 18,
    width: options.width - 36,
    height: 18,
    text: options.label.toUpperCase(),
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: options.labelColor,
    name: `${options.name}-label`,
  });
  textBox(slide, {
    left: options.left + 18,
    top: options.top + 48,
    width: options.width - 36,
    height: 64,
    text: options.value,
    fontSize: options.valueSize ?? 30,
    bold: true,
    typeface: FONTS.title,
    color: options.valueColor,
    lineSpacing: 0.96,
    name: `${options.name}-value`,
  });
  if (options.note) {
    textBox(slide, {
      left: options.left + 18,
      top: options.top + options.height - 54,
      width: options.width - 36,
      height: 38,
      text: options.note,
      fontSize: 13,
      typeface: FONTS.body,
      color: options.noteColor,
      lineSpacing: 1.1,
      name: `${options.name}-note`,
    });
  }
}

function networkNode(slide, options) {
  const node = ellipse(slide, {
    left: options.left,
    top: options.top,
    width: options.size,
    height: options.size,
    fill: options.fill,
    line: options.line,
    name: options.name,
  });
  if (options.label) {
    textBox(slide, {
      left: options.left - 14,
      top: options.top + options.size + 8,
      width: options.size + 28,
      height: 20,
      text: options.label,
      fontSize: 11,
      typeface: FONTS.mono,
      align: "center",
      color: options.labelColor,
      name: `${options.name}-label`,
    });
  }
  return node;
}

function connect(slide, fromShape, toShape, options = {}) {
  return slide.shapes.connect(fromShape, toShape, {
    kind: options.kind ?? "straight",
    fromSide: options.fromSide,
    toSide: options.toSide,
    line: options.line ?? { style: "solid", fill: COLORS.darkLine, width: 2 },
  });
}

function ambientDarkDecoration(slide) {
  ellipse(slide, {
    left: 1010,
    top: -80,
    width: 340,
    height: 340,
    fill: "none",
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    name: "ambient-ring-top",
  });
  ellipse(slide, {
    left: 930,
    top: 420,
    width: 390,
    height: 390,
    fill: "none",
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    name: "ambient-ring-bottom",
  });
}

function ambientLightDecoration(slide) {
  ellipse(slide, {
    left: 1060,
    top: -110,
    width: 290,
    height: 290,
    fill: "none",
    line: { style: "solid", fill: "#eadfce", width: 1 },
    name: "light-ring-top",
  });
  ellipse(slide, {
    left: -110,
    top: 525,
    width: 260,
    height: 260,
    fill: "none",
    line: { style: "solid", fill: "#eadfce", width: 1 },
    name: "light-ring-bottom",
  });
}

function slide01(slide, index, total) {
  slide.background.fill = DARK_BG;
  ambientDarkDecoration(slide);

  addTitleBlock(slide, {
    kicker: "semester proposal",
    left: PAGE.left,
    top: 76,
    width: 620,
    height: 340,
    title: "Mental Health Risk\nDetection using\nWeb Content Mining\nand Social Network\nAnalysis",
    fontSize: 50,
    dark: true,
    accent: COLORS.aqua,
    lineSpacing: 0.94,
    name: "cover-title",
  });

  addChip(slide, {
    left: PAGE.left,
    top: 444,
    width: 190,
    text: "WEB CONTENT MINING",
    dark: true,
    color: COLORS.darkText,
  });
  addChip(slide, {
    left: PAGE.left + 204,
    top: 444,
    width: 172,
    text: "SENTIMENT + OPINION",
    dark: true,
    color: COLORS.darkText,
  });
  addChip(slide, {
    left: PAGE.left + 390,
    top: 444,
    width: 214,
    text: "SOCIAL NETWORK ANALYSIS",
    dark: true,
    color: COLORS.darkText,
  });

  panel(slide, {
    left: 744,
    top: 118,
    width: 422,
    height: 360,
    fill: COLORS.darkSurface,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-lg",
    name: "cover-facts-surface",
  });
  textBox(slide, {
    left: 776,
    top: 150,
    width: 170,
    height: 18,
    text: "PROPOSED BUILD",
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: COLORS.darkMuted,
    name: "cover-facts-kicker",
  });
  addMetricTile(slide, {
    left: 776,
    top: 184,
    width: 166,
    height: 118,
    fill: COLORS.darkSurface2,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    label: "Data",
    value: "Reddit\nsnapshots",
    valueSize: 26,
    labelColor: COLORS.mint,
    valueColor: COLORS.darkText,
    note: "Public dataset first",
    noteColor: COLORS.darkMuted,
    shadow: "shadow-sm",
    name: "cover-data-tile",
  });
  addMetricTile(slide, {
    left: 958,
    top: 184,
    width: 166,
    height: 118,
    fill: COLORS.darkSurface2,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    label: "Models",
    value: "TF-IDF +\nTransformer",
    valueSize: 22,
    labelColor: COLORS.aqua,
    valueColor: COLORS.darkText,
    note: "Classical + final",
    noteColor: COLORS.darkMuted,
    shadow: "shadow-sm",
    name: "cover-models-tile",
  });
  addMetricTile(slide, {
    left: 776,
    top: 320,
    width: 166,
    height: 118,
    fill: COLORS.darkSurface2,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    label: "Network",
    value: "PageRank\n+ HITS",
    valueSize: 24,
    labelColor: COLORS.amber,
    valueColor: COLORS.darkText,
    note: "Community ranking",
    noteColor: COLORS.darkMuted,
    shadow: "shadow-sm",
    name: "cover-network-tile",
  });
  addMetricTile(slide, {
    left: 958,
    top: 320,
    width: 166,
    height: 118,
    fill: COLORS.darkSurface2,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    label: "Demo",
    value: "Faculty\ndemo flow",
    valueSize: 24,
    labelColor: COLORS.coral,
    valueColor: COLORS.darkText,
    note: "Questions first",
    noteColor: COLORS.darkMuted,
    shadow: "shadow-sm",
    name: "cover-demo-tile",
  });

  const coverNodes = [
    networkNode(slide, {
      left: 1118,
      top: 104,
      size: 22,
      fill: COLORS.mint,
      line: NO_LINE,
      name: "cover-node-1",
    }),
    networkNode(slide, {
      left: 1158,
      top: 132,
      size: 14,
      fill: COLORS.aqua,
      line: NO_LINE,
      name: "cover-node-2",
    }),
    networkNode(slide, {
      left: 1094,
      top: 152,
      size: 12,
      fill: COLORS.coral,
      line: NO_LINE,
      name: "cover-node-3",
    }),
  ];
  connect(slide, coverNodes[0], coverNodes[1], {
    line: { style: "solid", fill: COLORS.darkMuted, width: 1.4 },
  });
  connect(slide, coverNodes[0], coverNodes[2], {
    line: { style: "solid", fill: COLORS.darkMuted, width: 1.4 },
  });

  textBox(slide, {
    left: PAGE.left,
    top: 568,
    width: 760,
    height: 24,
    text: "Team: Syed Abbas • Rizee P J • Dhritiman • Sayam Jain",
    fontSize: 13,
    typeface: FONTS.body,
    color: COLORS.darkMuted,
    name: "cover-team",
  });

  footer(
    slide,
    index,
    total,
    "Project proposal deck • Based on the current team plan • No implementation results shown yet",
    true,
  );
}

function slide02(slide, index, total) {
  slide.background.fill = LIGHT_BG;
  ambientLightDecoration(slide);

  addTitleBlock(slide, {
    kicker: "project introduction",
    left: PAGE.left,
    top: 70,
    width: 610,
    height: 156,
    title: "This project proposes a semester prototype for mental health risk detection on social media.",
    dark: false,
    accent: COLORS.coral,
    name: "introduction-title",
  });

  panel(slide, {
    left: 80,
    top: 246,
    width: 292,
    height: 306,
    fill: COLORS.lightSurface,
    line: { style: "solid", fill: COLORS.line, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "intro-overview-card",
  });
  textBox(slide, {
    left: 108,
    top: 278,
    width: 236,
    height: 24,
    text: "What the project will do",
    fontSize: 16,
    bold: true,
    typeface: FONTS.title,
    color: COLORS.ink,
    name: "intro-overview-title",
  });
  bulletBox(slide, {
    left: 108,
    top: 318,
    width: 232,
    height: 196,
    items: [
      "Detect distress-related risk from public Reddit text.",
      "Tag likely indicator categories and emotion signals.",
      "Build a user interaction graph from reply behavior.",
      "Show explainable outputs in one faculty-ready demo.",
    ],
    fontSize: 15,
    color: COLORS.inkSoft,
    typeface: FONTS.body,
    lineSpacing: 1.15,
    name: "intro-overview-bullets",
  });

  const leftBox = panel(slide, {
    left: 412,
    top: 266,
    width: 214,
    height: 182,
    fill: COLORS.greenSoft,
    line: { style: "solid", fill: "#bee8d6", width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "intro-text-card",
  });
  textBox(slide, {
    left: 438,
    top: 296,
    width: 158,
    height: 20,
    text: "TEXT ANALYSIS",
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: "#357157",
    name: "intro-text-kicker",
  });
  textBox(slide, {
    left: 438,
    top: 332,
    width: 160,
    height: 88,
    text: "Risk scores,\nsentiment signals,\nand category tags",
    fontSize: 25,
    bold: true,
    typeface: FONTS.title,
    color: COLORS.ink,
    lineSpacing: 0.98,
    name: "intro-text-body",
  });

  const rightBox = panel(slide, {
    left: 652,
    top: 266,
    width: 214,
    height: 182,
    fill: COLORS.blueSoft,
    line: { style: "solid", fill: "#b9daf4", width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "intro-network-card",
  });
  textBox(slide, {
    left: 678,
    top: 296,
    width: 158,
    height: 20,
    text: "NETWORK ANALYSIS",
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: "#356f98",
    name: "intro-network-kicker",
  });
  textBox(slide, {
    left: 678,
    top: 332,
    width: 162,
    height: 88,
    text: "Communities\nBridge users\nInfluence patterns",
    fontSize: 25,
    bold: true,
    typeface: FONTS.title,
    color: COLORS.ink,
    lineSpacing: 0.98,
    name: "intro-network-body",
  });

  const insightBox = panel(slide, {
    left: 892,
    top: 266,
    width: 230,
    height: 182,
    fill: COLORS.lightSurface,
    line: { style: "solid", fill: COLORS.line, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-md",
    name: "intro-output-card",
  });
  textBox(slide, {
    left: 918,
    top: 296,
    width: 164,
    height: 22,
    text: "FINAL OUTPUT",
    fontSize: 12,
    bold: true,
    typeface: FONTS.mono,
    color: COLORS.inkSoft,
    name: "intro-output-kicker",
  });
  textBox(slide, {
    left: 916,
    top: 332,
    width: 168,
    height: 102,
    text: "One integrated prototype that explains who looks at risk, where they sit socially, and why.",
    fontSize: 18,
    bold: true,
    typeface: FONTS.title,
    color: COLORS.ink,
    lineSpacing: 1.02,
    name: "intro-output-text",
  });

  connect(slide, leftBox, insightBox, {
    line: { style: "solid", fill: COLORS.inkSoft, width: 2 },
    fromSide: "right",
    toSide: "left",
  });
  connect(slide, rightBox, insightBox, {
    line: { style: "solid", fill: COLORS.inkSoft, width: 2 },
    fromSide: "right",
    toSide: "left",
  });

  panel(slide, {
    left: 412,
    top: 480,
    width: 710,
    height: 92,
    fill: COLORS.lightSurface,
    line: { style: "solid", fill: COLORS.line, width: 1 },
    borderRadius: "rounded-2xl",
    shadow: "shadow-sm",
    name: "intro-bottom-strip",
  });
  textBox(slide, {
    left: 440,
    top: 504,
    width: 656,
    height: 44,
    text: "The project combines dataset preparation, NLP analysis, graph analytics, APIs, and dashboard reporting into one semester-scale system.",
    fontSize: 17,
    typeface: FONTS.body,
    color: COLORS.ink,
    lineSpacing: 1.08,
    name: "intro-bottom-text",
  });

  footer(slide, index, total, "Project introduction • high-level system purpose before implementation details", false);
}

function slide03(slide, index, total) {
  slide.background.fill = DARK_BG;
  ambientDarkDecoration(slide);

  addTitleBlock(slide, {
    kicker: "syllabus fit",
    left: PAGE.left,
    top: 70,
    width: 548,
    height: 120,
    title: "The proposal is tightly aligned with the syllabus, not just with modern AI.",
    subtitle:
      "Each major project component maps directly to course techniques, which makes the deck safer for faculty review and stronger for viva.",
    subtitleTopOffset: 150,
    subtitleHeight: 60,
    subtitleSize: 18,
    dark: true,
    accent: COLORS.amber,
    name: "syllabus-title",
  });

  const colXs = [80, 334, 620];
  const colWs = [230, 258, 474];
  panel(slide, {
    left: 80,
    top: 246,
    width: 1014,
    height: 52,
    fill: COLORS.darkSurface2,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    borderRadius: "rounded-2xl",
    name: "syllabus-header-row",
  });
  const headers = ["Syllabus module", "Project technique", "Why it belongs in the deck"];
  headers.forEach((header, idx) => {
    textBox(slide, {
      left: colXs[idx] + 16,
      top: 264,
      width: colWs[idx] - 32,
      height: 18,
      text: header.toUpperCase(),
      fontSize: 11,
      bold: true,
      typeface: FONTS.mono,
      color: COLORS.darkText,
      name: `syllabus-header-${idx + 1}`,
    });
  });

  const rows = [
    {
      y: 312,
      module: "Web Content Mining",
      technique: "Preprocessing, TF-IDF, VSM, classification",
      note: "Grounds the proposal in classical IR and ML before the transformer layer.",
      fill: COLORS.darkSurface,
    },
    {
      y: 380,
      module: "Sentiment Analysis / Opinion Mining",
      technique: "Emotion and sentiment as supporting signals",
      note: "Keeps sentiment separate from risk detection, which is academically cleaner.",
      fill: COLORS.darkSurface2,
    },
    {
      y: 448,
      module: "Structure Mining",
      technique: "Reply graph, link patterns, no live crawler yet",
      note: "Acknowledges crawler topics while justifying an offline prototype for feasibility.",
      fill: COLORS.darkSurface,
    },
    {
      y: 516,
      module: "Social Network Analysis",
      technique: "Communities, ego-networks, bridge users, influence",
      note: "Turns the project from text mining alone into a full social network analysis case.",
      fill: COLORS.darkSurface2,
    },
    {
      y: 584,
      module: "PageRank and HITS",
      technique: "Influencer ranking and hub-authority roles",
      note: "Directly incorporates the link-analysis methods named in the syllabus.",
      fill: COLORS.darkSurface,
    },
  ];

  rows.forEach((row, rowIndex) => {
    panel(slide, {
      left: 80,
      top: row.y,
      width: 1014,
      height: 56,
      fill: row.fill,
      line: { style: "solid", fill: COLORS.darkLine, width: 1 },
      borderRadius: "rounded-xl",
      name: `syllabus-row-${rowIndex + 1}`,
    });
    textBox(slide, {
      left: colXs[0] + 16,
      top: row.y + 12,
      width: colWs[0] - 32,
      height: 30,
      text: row.module,
      fontSize: 16,
      bold: true,
      typeface: FONTS.body,
      color: COLORS.darkText,
      lineSpacing: 1.02,
      name: `syllabus-row-module-${rowIndex + 1}`,
    });
    textBox(slide, {
      left: colXs[1] + 16,
      top: row.y + 12,
      width: colWs[1] - 32,
      height: 30,
      text: row.technique,
      fontSize: 15,
      typeface: FONTS.body,
      color: COLORS.darkText,
      lineSpacing: 1.05,
      name: `syllabus-row-technique-${rowIndex + 1}`,
    });
    textBox(slide, {
      left: colXs[2] + 16,
      top: row.y + 12,
      width: colWs[2] - 32,
      height: 30,
      text: row.note,
      fontSize: 14,
      typeface: FONTS.body,
      color: COLORS.darkMuted,
      lineSpacing: 1.08,
      name: `syllabus-row-note-${rowIndex + 1}`,
    });
  });

  footer(slide, index, total, "Source: CSI3033 Web Mining and Social Network Analysis syllabus", true);
}

function slide04(slide, index, total) {
  slide.background.fill = LIGHT_BG;
  ambientLightDecoration(slide);

  addTitleBlock(slide, {
    kicker: "implementation scope",
    left: PAGE.left,
    top: 72,
    width: 620,
    height: 148,
    title: "The implementation will be built in clear layers so the full project is demo-ready.",
    dark: false,
    accent: COLORS.mint,
    name: "implementation-scope-title",
  });

  const cards = [
    {
      left: 82,
      fill: COLORS.lightSurface,
      kickerText: "DATA FOUNDATION",
      accent: COLORS.coral,
      title: "Data import, cleaning, and storage",
      items: [
        "Import prepared Reddit dataset snapshots",
        "Clean text and normalize metadata",
        "Anonymize users and preserve traceability",
        "Store users, posts, interactions, and runs in the database",
      ],
    },
    {
      left: 412,
      fill: COLORS.greenSoft,
      kickerText: "NLP LAYER",
      accent: COLORS.mint,
      title: "Risk detection and text analytics",
      items: [
        "Build TF-IDF and Vector Space baselines",
        "Train or fine-tune the main risk detector",
        "Run sentiment and emotion analysis separately",
        "Add second-stage indicator category tagging",
      ],
    },
    {
      left: 742,
      fill: COLORS.lightSoft,
      kickerText: "GRAPH + DELIVERY",
      accent: COLORS.aqua,
      title: "Network analysis and faculty-facing outputs",
      items: [
        "Construct interaction graphs and detect communities",
        "Compute PageRank, HITS, betweenness, and bridge logic",
        "Expose APIs and summary artifacts for each run",
        "Build dashboard views for users, communities, influence, and evaluation",
      ],
    },
  ];

  cards.forEach((card, idx) => {
    panel(slide, {
      left: card.left,
      top: 246,
      width: 280,
      height: 322,
      fill: card.fill,
      line: { style: "solid", fill: COLORS.line, width: 1 },
      borderRadius: "rounded-3xl",
      shadow: "shadow-sm",
      name: `scope-card-${idx + 1}`,
    });
    kicker(slide, card.kickerText, card.left + 24, 272, false, card.accent);
    textBox(slide, {
      left: card.left + 24,
      top: 312,
      width: 232,
      height: 58,
      text: card.title,
      fontSize: 24,
      bold: true,
      typeface: FONTS.title,
      color: COLORS.ink,
      lineSpacing: 0.98,
      name: `scope-card-title-${idx + 1}`,
    });
    bulletBox(slide, {
      left: card.left + 24,
      top: 392,
      width: 232,
      height: 146,
      items: card.items,
      fontSize: 14,
      color: COLORS.inkSoft,
      typeface: FONTS.body,
      lineSpacing: 1.13,
      name: `scope-card-bullets-${idx + 1}`,
    });
  });

  panel(slide, {
    left: 82,
    top: 590,
    width: 940,
    height: 32,
    fill: COLORS.lightSurface,
    line: { style: "solid", fill: COLORS.line, width: 1 },
    borderRadius: "rounded-xl",
    name: "implementation-strip",
  });
  textBox(slide, {
    left: 104,
    top: 599,
    width: 896,
    height: 14,
    text: "Planned deliverables inside the project: working prototype, evaluation tables, dashboard views, architecture diagram, report material, and final demo story.",
    fontSize: 12,
    typeface: FONTS.mono,
    color: COLORS.inkSoft,
    align: "center",
    name: "implementation-strip-text",
  });

  footer(slide, index, total, "Implementation scope • the deck now moves from introduction into build details", false);
}

function slide05(slide, index, total) {
  slide.background.fill = DARK_BG;
  ambientDarkDecoration(slide);

  addTitleBlock(slide, {
    kicker: "data strategy",
    left: PAGE.left,
    top: 70,
    width: 546,
    height: 120,
    title: "Public Reddit benchmarks give enough signal without the risk of live crawling.",
    subtitle:
      "The dataset plan stays ethical, reproducible, and realistic for a semester prototype while still covering core web mining tasks.",
    subtitleTopOffset: 146,
    subtitleHeight: 56,
    subtitleSize: 17,
    dark: true,
    accent: COLORS.mint,
    name: "data-title",
  });

  panel(slide, {
    left: 82,
    top: 282,
    width: 460,
    height: 296,
    fill: COLORS.darkSurface,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "dataset-lane",
  });
  textBox(slide, {
    left: 110,
    top: 312,
    width: 220,
    height: 18,
    text: "DATASET SELECTION",
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: COLORS.darkMuted,
    name: "dataset-lane-kicker",
  });
  addMetricTile(slide, {
    left: 110,
    top: 350,
    width: 184,
    height: 180,
    fill: COLORS.darkSurface2,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    label: "Primary",
    value: "SMHD or\nsimilar set",
    valueSize: 28,
    labelColor: COLORS.mint,
    valueColor: COLORS.darkText,
    note: "Main supervised risk benchmark",
    noteColor: COLORS.darkMuted,
    shadow: "shadow-sm",
    name: "primary-dataset",
  });
  addMetricTile(slide, {
    left: 314,
    top: 350,
    width: 184,
    height: 180,
    fill: COLORS.darkSurface2,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    label: "Secondary",
    value: "Dreaddit or\neRisk-style",
    valueSize: 26,
    labelColor: COLORS.aqua,
    valueColor: COLORS.darkText,
    note: "Robustness and comparison check",
    noteColor: COLORS.darkMuted,
    shadow: "shadow-sm",
    name: "secondary-dataset",
  });

  panel(slide, {
    left: 574,
    top: 282,
    width: 548,
    height: 296,
    fill: COLORS.darkSurface2,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "ethics-lane",
  });
  textBox(slide, {
    left: 604,
    top: 312,
    width: 248,
    height: 18,
    text: "ETHICS AND FEASIBILITY",
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: COLORS.darkMuted,
    name: "ethics-lane-kicker",
  });
  bulletBox(slide, {
    left: 604,
    top: 350,
    width: 278,
    height: 166,
    items: [
      "Anonymize usernames into internal identifiers.",
      "Keep raw and cleaned text separately for traceability.",
      "Remove deleted and empty posts before analysis.",
      "Use no live API calls in the first prototype.",
    ],
    fontSize: 16,
    color: COLORS.darkText,
    typeface: FONTS.body,
    lineSpacing: 1.12,
    name: "ethics-bullets",
  });
  panel(slide, {
    left: 908,
    top: 350,
    width: 184,
    height: 176,
    fill: COLORS.darkSurface,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    borderRadius: "rounded-2xl",
    name: "no-crawler-card",
  });
  textBox(slide, {
    left: 930,
    top: 376,
    width: 136,
    height: 18,
    text: "WHY NO CRAWLER?",
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: COLORS.amber,
    name: "no-crawler-kicker",
  });
  textBox(slide, {
    left: 930,
    top: 410,
    width: 136,
    height: 76,
    text: "An offline public snapshot is safer, faster, and more realistic for a stable semester prototype.",
    fontSize: 15,
    typeface: FONTS.body,
    color: COLORS.darkText,
    lineSpacing: 1.12,
    name: "no-crawler-body",
  });

  footer(
    slide,
    index,
    total,
    "Sources: project plan • planned benchmark families named in the proposal; not yet collected in this deck",
    true,
  );
}

function slide06(slide, index, total) {
  slide.background.fill = LIGHT_BG;
  ambientLightDecoration(slide);

  addTitleBlock(slide, {
    kicker: "content mining",
    left: PAGE.left,
    top: 70,
    width: 566,
    height: 204,
    title: "The content-mining pipeline combines classical web mining foundations with stronger language models.",
    dark: false,
    accent: COLORS.aqua,
    name: "content-title",
  });

  const flowItems = [
    { x: 88, label: "Raw posts", note: "Public Reddit snapshots", fill: COLORS.lightSurface },
    { x: 280, label: "Clean + anonymize", note: "Normalized text and metadata", fill: COLORS.lightSoft },
    { x: 472, label: "TF-IDF / VSM", note: "Classical representation layer", fill: COLORS.greenSoft },
    { x: 664, label: "Baseline models", note: "Naive Bayes and SVM / LogReg", fill: COLORS.blueSoft },
    { x: 856, label: "Transformer model", note: "Stronger final detector", fill: COLORS.lightSurface },
    { x: 1048, label: "Planned outputs", note: "Risk score + categories", fill: COLORS.lightSoft },
  ];

  let previous = undefined;
  flowItems.forEach((item, idx) => {
    const card = panel(slide, {
      left: item.x,
      top: 296,
      width: 150,
      height: 168,
      fill: item.fill,
      line: { style: "solid", fill: COLORS.line, width: 1 },
      borderRadius: "rounded-3xl",
      shadow: "shadow-sm",
      name: `content-flow-card-${idx + 1}`,
    });
    textBox(slide, {
      left: item.x + 18,
      top: 326,
      width: 114,
      height: 54,
      text: item.label,
      fontSize: 22,
      bold: true,
      typeface: FONTS.title,
      color: COLORS.ink,
      lineSpacing: 0.97,
      align: "center",
      name: `content-flow-label-${idx + 1}`,
    });
    textBox(slide, {
      left: item.x + 18,
      top: 392,
      width: 114,
      height: 44,
      text: item.note,
      fontSize: 13,
      typeface: FONTS.body,
      color: COLORS.inkSoft,
      lineSpacing: 1.08,
      align: "center",
      name: `content-flow-note-${idx + 1}`,
    });
    if (previous) {
      connect(slide, previous, card, {
        fromSide: "right",
        toSide: "left",
        line: { style: "solid", fill: COLORS.inkSoft, width: 2 },
      });
    }
    previous = card;
  });

  panel(slide, {
    left: 884,
    top: 504,
    width: 316,
    height: 92,
    fill: COLORS.lightSurface,
    line: { style: "solid", fill: COLORS.line, width: 1 },
    borderRadius: "rounded-2xl",
    shadow: "shadow-sm",
    name: "side-signal-card",
  });
  textBox(slide, {
    left: 908,
    top: 526,
    width: 126,
    height: 18,
    text: "SIDE SIGNAL",
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: COLORS.coral,
    name: "side-signal-kicker",
  });
  textBox(slide, {
    left: 908,
    top: 552,
    width: 266,
    height: 26,
    text: "Sentiment and opinion mining stay separate and support interpretation rather than replacing the risk model.",
    fontSize: 14,
    typeface: FONTS.body,
    color: COLORS.inkSoft,
    lineSpacing: 1.12,
    name: "side-signal-body",
  });

  footer(slide, index, total, "Methods aligned to preprocessing, vector space representation, and classification topics", false);
}

function slide07(slide, index, total) {
  slide.background.fill = DARK_BG;
  ambientDarkDecoration(slide);

  addTitleBlock(slide, {
    kicker: "model roles",
    left: PAGE.left,
    top: 70,
    width: 568,
    height: 120,
    title: "Risk detection, sentiment, and indicator tagging serve different analytical roles.",
    subtitle:
      "Separating these tasks makes the project more academically precise and prevents the deck from overselling a single model as the answer to everything.",
    subtitleTopOffset: 148,
    subtitleHeight: 70,
    subtitleSize: 18,
    dark: true,
    accent: COLORS.coral,
    name: "roles-title",
  });

  const roleCards = [
    {
      left: 82,
      width: 310,
      kickerText: "MAIN TASK",
      accent: COLORS.mint,
      title: "Risk detector",
      body: "Predicts distress or risk level from post text and later contributes to user-level summaries.",
      fill: COLORS.darkSurface,
    },
    {
      left: 412,
      width: 238,
      kickerText: "SUPPORT",
      accent: COLORS.aqua,
      title: "Sentiment and opinion",
      body: "Measures emotional tone and topic-associated polarity without pretending to be a diagnostic signal.",
      fill: COLORS.darkSurface2,
    },
    {
      left: 670,
      width: 452,
      kickerText: "SECOND STAGE",
      accent: COLORS.amber,
      title: "Indicator categories",
      body: "Maps content into proposal categories such as depression, anxiety, loneliness, burnout, and social isolation after the main risk step.",
      fill: COLORS.darkSurface,
    },
  ];

  roleCards.forEach((card, idx) => {
    panel(slide, {
      left: card.left,
      top: 286,
      width: card.width,
      height: 178,
      fill: card.fill,
      line: { style: "solid", fill: COLORS.darkLine, width: 1 },
      borderRadius: "rounded-3xl",
      shadow: "shadow-sm",
      name: `role-card-${idx + 1}`,
    });
    kicker(slide, card.kickerText, card.left + 22, 312, true, card.accent);
    textBox(slide, {
      left: card.left + 22,
      top: 352,
      width: card.width - 44,
      height: 34,
      text: card.title,
      fontSize: 28,
      bold: true,
      typeface: FONTS.title,
      color: COLORS.darkText,
      name: `role-card-title-${idx + 1}`,
    });
    textBox(slide, {
      left: card.left + 22,
      top: 398,
      width: card.width - 44,
      height: 52,
      text: card.body,
      fontSize: 16,
      typeface: FONTS.body,
      color: COLORS.darkMuted,
      lineSpacing: 1.12,
      name: `role-card-body-${idx + 1}`,
    });
  });

  panel(slide, {
    left: 82,
    top: 510,
    width: 1040,
    height: 92,
    fill: COLORS.darkSurface2,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    borderRadius: "rounded-2xl",
    name: "comparison-rail",
  });
  textBox(slide, {
    left: 106,
    top: 532,
    width: 170,
    height: 18,
    text: "MODEL COMPARISON",
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: COLORS.darkMuted,
    name: "comparison-kicker",
  });
  ["Naive Bayes", "SVM / LogReg", "Transformer", "Error analysis"].forEach((label, idx) => {
     addChip(slide, {
      left: 302 + idx * 184,
      top: 530,
      width: 160,
      text: label.toUpperCase(),
      dark: true,
      fill: idx === 2 ? COLORS.darkSurface : COLORS.darkSurface2,
      line: {
        style: "solid",
        fill: idx === 2 ? COLORS.aqua : COLORS.darkLine,
        width: idx === 2 ? 2 : 1,
      },
      color: COLORS.darkText,
    });
  });
  textBox(slide, {
    left: 106,
    top: 560,
    width: 910,
    height: 22,
    text: "The deck promises a comparison path, not just a final model claim.",
    fontSize: 15,
    typeface: FONTS.body,
    color: COLORS.darkText,
    name: "comparison-note",
  });

  footer(slide, index, total, "Task separation improves evaluation clarity and project defensibility", true);
}

function slide08(slide, index, total) {
  slide.background.fill = LIGHT_BG;
  ambientLightDecoration(slide);

  addTitleBlock(slide, {
    kicker: "network mining",
    left: PAGE.left,
    top: 70,
    width: 570,
    height: 120,
    title: "Network mining turns isolated predictions into community and influence analysis.",
    subtitle:
      "This is where the project becomes visibly different from a normal text classification demo.",
    subtitleTopOffset: 146,
    subtitleHeight: 52,
    subtitleSize: 18,
    dark: false,
    accent: COLORS.amber,
    name: "network-title",
  });

  panel(slide, {
    left: 82,
    top: 262,
    width: 680,
    height: 328,
    fill: COLORS.lightSurface,
    line: { style: "solid", fill: COLORS.line, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "network-map-card",
  });

  const clusters = [
    { color: COLORS.mint, nodes: [[166, 340], [238, 294], [302, 368], [242, 422], [348, 324]] },
    { color: COLORS.aqua, nodes: [[442, 326], [514, 280], [596, 340], [506, 394], [628, 286]] },
    { color: COLORS.coral, nodes: [[414, 470], [486, 530], [564, 468], [626, 532], [682, 470]] },
  ];

  const allNodes = [];
  clusters.forEach((cluster, clusterIndex) => {
    cluster.nodes.forEach((nodePos, nodeIndex) => {
      allNodes.push(
        networkNode(slide, {
          left: nodePos[0],
          top: nodePos[1],
          size: nodeIndex === 0 ? 22 : 18,
          fill: cluster.color,
          line: NO_LINE,
          name: `graph-node-${clusterIndex + 1}-${nodeIndex + 1}`,
        }),
      );
    });
  });

  [
    [0, 1], [1, 2], [1, 3], [2, 4], [3, 4],
    [5, 6], [6, 7], [6, 8], [7, 9], [5, 7],
    [10, 11], [11, 12], [11, 13], [12, 14], [10, 12],
    [4, 5], [8, 10], [2, 10],
  ].forEach(([a, b], idx) => {
    connect(slide, allNodes[a], allNodes[b], {
      line: {
        style: "solid",
        fill: idx >= 15 ? COLORS.inkSoft : "#a9bccc",
        width: idx >= 15 ? 2.2 : 1.4,
      },
    });
  });

  textBox(slide, {
    left: 130,
    top: 558,
    width: 550,
    height: 20,
    text: "Communities reveal clusters; bridge links reveal who may connect emotional contexts across groups.",
    fontSize: 14,
    typeface: FONTS.body,
    color: COLORS.inkSoft,
    align: "center",
    name: "network-caption",
  });

  const metricCards = [
    { top: 280, label: "PageRank", note: "High-visibility actors in the reply graph", accent: COLORS.mint },
    { top: 354, label: "HITS", note: "Hub-authority style prominence patterns", accent: COLORS.aqua },
    { top: 428, label: "Betweenness", note: "Bridge users between otherwise separate groups", accent: COLORS.coral },
    { top: 502, label: "Ego network", note: "Local neighborhood context around one user", accent: COLORS.amber },
  ];
  metricCards.forEach((card, idx) => {
    panel(slide, {
      left: 794,
      top: card.top,
      width: 330,
      height: 60,
      fill: COLORS.lightSurface,
      line: { style: "solid", fill: COLORS.line, width: 1 },
      borderRadius: "rounded-2xl",
      shadow: "shadow-sm",
      name: `network-metric-card-${idx + 1}`,
    });
    lineRect(slide, {
      left: 818,
      top: card.top + 28,
      width: 22,
      height: 2,
      fill: card.accent,
      name: `network-metric-accent-${idx + 1}`,
    });
    textBox(slide, {
      left: 852,
      top: card.top + 16,
      width: 110,
      height: 18,
      text: card.label.toUpperCase(),
      fontSize: 11,
      bold: true,
      typeface: FONTS.mono,
      color: COLORS.inkSoft,
      name: `network-metric-label-${idx + 1}`,
    });
    textBox(slide, {
      left: 852,
      top: card.top + 34,
      width: 246,
      height: 18,
      text: card.note,
      fontSize: 14,
      typeface: FONTS.body,
      color: COLORS.ink,
      name: `network-metric-note-${idx + 1}`,
    });
  });

  footer(slide, index, total, "Methods explicitly include communities, bridge users, PageRank, and HITS", false);
}

function slide09(slide, index, total) {
  slide.background.fill = DARK_BG;
  ambientDarkDecoration(slide);

  addTitleBlock(slide, {
    kicker: "architecture",
    left: PAGE.left,
    top: 70,
    width: 554,
    height: 120,
    title: "One integrated pipeline will connect data ingestion, analysis, storage, and dashboard outputs.",
    subtitle:
      "The stack matters, but it is presented here as the delivery path for mining techniques rather than as the main story.",
    subtitleTopOffset: 148,
    subtitleHeight: 60,
    subtitleSize: 18,
    dark: true,
    accent: COLORS.aqua,
    name: "architecture-title",
  });

  const layerDefs = [
    { top: 260, width: 688, fill: COLORS.darkSurface2, label: "Sources", note: "Prepared Reddit datasets and metadata snapshots" },
    { top: 332, width: 688, fill: COLORS.darkSurface, label: "Content mining engine", note: "Preprocessing, TF-IDF, baselines, transformer, sentiment, indicator tags" },
    { top: 404, width: 688, fill: COLORS.darkSurface2, label: "Network analytics engine", note: "Graph construction, communities, PageRank, HITS, bridge-user logic" },
    { top: 476, width: 688, fill: COLORS.darkSurface, label: "Storage and services", note: "PostgreSQL, analysis runs, FastAPI endpoints, reproducible artifacts" },
    { top: 548, width: 688, fill: COLORS.darkSurface2, label: "Faculty-facing outputs", note: "Dashboard, user view, community view, evaluation, summary report" },
  ];

  const layerShapes = layerDefs.map((layer, idx) => {
    const shape = panel(slide, {
      left: 82,
      top: layer.top,
      width: layer.width,
      height: 54,
      fill: layer.fill,
      line: { style: "solid", fill: COLORS.darkLine, width: 1 },
      borderRadius: "rounded-2xl",
      name: `architecture-layer-${idx + 1}`,
    });
    textBox(slide, {
      left: 106,
      top: layer.top + 14,
      width: 180,
      height: 20,
      text: layer.label.toUpperCase(),
      fontSize: 11,
      bold: true,
      typeface: FONTS.mono,
      color: COLORS.darkMuted,
      name: `architecture-layer-label-${idx + 1}`,
    });
    textBox(slide, {
      left: 290,
      top: layer.top + 12,
      width: 454,
      height: 24,
      text: layer.note,
      fontSize: 15,
      typeface: FONTS.body,
      color: COLORS.darkText,
      lineSpacing: 1.06,
      name: `architecture-layer-note-${idx + 1}`,
    });
    return shape;
  });

  for (let indexLayer = 0; indexLayer < layerShapes.length - 1; indexLayer += 1) {
    connect(slide, layerShapes[indexLayer], layerShapes[indexLayer + 1], {
      fromSide: "bottom",
      toSide: "top",
      line: { style: "solid", fill: COLORS.darkMuted, width: 1.8 },
    });
  }

  panel(slide, {
    left: 820,
    top: 262,
    width: 302,
    height: 340,
    fill: COLORS.darkSurface,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "planned-stack-card",
  });
  textBox(slide, {
    left: 846,
    top: 292,
    width: 180,
    height: 18,
    text: "PLANNED STACK",
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: COLORS.darkMuted,
    name: "planned-stack-kicker",
  });
  bulletBox(slide, {
    left: 846,
    top: 326,
    width: 246,
    height: 200,
    items: [
      "Python 3.11 + Hugging Face + scikit-learn",
      "NetworkX with igraph / Leiden for communities",
      "PostgreSQL + SQLAlchemy for structured storage",
      "FastAPI for the pipeline interface",
      "Streamlit for the faculty demo layer",
    ],
    fontSize: 16,
    color: COLORS.darkText,
    typeface: FONTS.body,
    lineSpacing: 1.13,
    name: "planned-stack-bullets",
  });

  footer(slide, index, total, "Stack is included as implementation plumbing, not as the primary academic claim", true);
}

function slide10(slide, index, total) {
  slide.background.fill = LIGHT_BG;
  ambientLightDecoration(slide);

  addTitleBlock(slide, {
    kicker: "demo design",
    left: PAGE.left,
    top: 70,
    width: 566,
    height: 120,
    title: "The final demo will answer faculty questions, not just show a dashboard.",
    subtitle:
      "This slide treats the interface as a storytelling device for the mining outputs rather than as a product mockup.",
    subtitleTopOffset: 146,
    subtitleHeight: 56,
    subtitleSize: 18,
    dark: false,
    accent: COLORS.coral,
    name: "demo-title",
  });

  const frames = [
    { left: 82, top: 268, width: 316, height: 182, title: "Overview", accent: COLORS.aqua },
    { left: 412, top: 268, width: 316, height: 182, title: "User analysis", accent: COLORS.mint },
    { left: 82, top: 470, width: 316, height: 120, title: "Community analysis", accent: COLORS.amber },
    { left: 412, top: 470, width: 316, height: 120, title: "Evaluation", accent: COLORS.coral },
  ];
  frames.forEach((frame, idx) => {
    panel(slide, {
      left: frame.left,
      top: frame.top,
      width: frame.width,
      height: frame.height,
      fill: COLORS.lightSurface,
      line: { style: "solid", fill: COLORS.line, width: 1 },
      borderRadius: "rounded-3xl",
      shadow: "shadow-sm",
      name: `demo-frame-${idx + 1}`,
    });
    lineRect(slide, {
      left: frame.left + 18,
      top: frame.top + 18,
      width: 40,
      height: 3,
      fill: frame.accent,
      name: `demo-frame-accent-${idx + 1}`,
    });
    textBox(slide, {
      left: frame.left + 18,
      top: frame.top + 34,
      width: 180,
      height: 18,
      text: frame.title.toUpperCase(),
      fontSize: 11,
      bold: true,
      typeface: FONTS.mono,
      color: COLORS.inkSoft,
      name: `demo-frame-title-${idx + 1}`,
    });
    lineRect(slide, {
      left: frame.left + 18,
      top: frame.top + 70,
      width: frame.width - 36,
      height: 1,
      fill: COLORS.line,
      name: `demo-frame-rule-${idx + 1}`,
    });
    if (idx < 2) {
      panel(slide, {
        left: frame.left + 18,
        top: frame.top + 88,
        width: frame.width - 180,
        height: frame.height - 110,
        fill: COLORS.lightMuted,
        line: { style: "solid", fill: "#e7dccd", width: 1 },
        borderRadius: "rounded-2xl",
        name: `demo-plot-${idx + 1}`,
      });
      panel(slide, {
        left: frame.left + frame.width - 140,
        top: frame.top + 88,
        width: 104,
        height: frame.height - 110,
        fill: COLORS.lightSurface,
        line: { style: "solid", fill: COLORS.line, width: 1 },
        borderRadius: "rounded-2xl",
        name: `demo-sidebar-${idx + 1}`,
      });
    } else {
      [0, 1, 2].forEach((subIdx) => {
        panel(slide, {
          left: frame.left + 18 + subIdx * 92,
          top: frame.top + 78,
          width: 74,
          height: 26,
          fill: COLORS.lightMuted,
          line: { style: "solid", fill: COLORS.line, width: 1 },
          borderRadius: "rounded-xl",
          name: `demo-mini-block-${idx + 1}-${subIdx + 1}`,
        });
      });
    }
  });

  panel(slide, {
    left: 776,
    top: 268,
    width: 346,
    height: 322,
    fill: COLORS.lightSurface,
    line: { style: "solid", fill: COLORS.line, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "demo-questions-card",
  });
  textBox(slide, {
    left: 804,
    top: 298,
    width: 188,
    height: 18,
    text: "FACULTY DEMO QUESTIONS",
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: COLORS.inkSoft,
    name: "demo-questions-kicker",
  });
  bulletBox(slide, {
    left: 804,
    top: 334,
    width: 284,
    height: 182,
    items: [
      "Show one at-risk user and explain why.",
      "Show one high-risk community.",
      "Show one bridge or influential user.",
      "Show one emotion trend.",
      "Compare a baseline with the final model.",
    ],
    fontSize: 15,
    color: COLORS.ink,
    typeface: FONTS.body,
    lineSpacing: 1.14,
    name: "demo-questions-bullets",
  });
  textBox(slide, {
    left: 804,
    top: 548,
    width: 284,
    height: 22,
    text: "If the story is easy to explain, the interface has done its job.",
    fontSize: 14,
    typeface: FONTS.body,
    color: COLORS.inkSoft,
    lineSpacing: 1.08,
    name: "demo-questions-note",
  });

  footer(slide, index, total, "Dashboard panels shown here are proposal wireframes, not implementation screenshots", false);
}

function slide11(slide, index, total) {
  slide.background.fill = DARK_BG;
  ambientDarkDecoration(slide);

  addTitleBlock(slide, {
    kicker: "evaluation",
    left: PAGE.left,
    top: 70,
    width: 548,
    height: 120,
    title: "Evaluation is built around comparison, not just accuracy.",
    subtitle:
      "The proposal is strongest when it promises clear baselines, target thresholds, and one or two interpretable case studies.",
    subtitleTopOffset: 148,
    subtitleHeight: 60,
    subtitleSize: 18,
    dark: true,
    accent: COLORS.amber,
    name: "evaluation-title",
  });

  const kpis = [
    {
      left: 82,
      top: 274,
      width: 232,
      height: 126,
      label: "Main risk task",
      value: "≥ 0.78",
      note: "Target macro F1 on held-out evaluation",
      labelColor: COLORS.mint,
    },
    {
      left: 334,
      top: 274,
      width: 232,
      height: 126,
      label: "Indicator tagging",
      value: "≥ 0.65",
      note: "Target macro F1 on validated subset",
      labelColor: COLORS.aqua,
    },
    {
      left: 82,
      top: 420,
      width: 232,
      height: 126,
      label: "Case study",
      value: "1+",
      note: "High-risk community with influencer context",
      labelColor: COLORS.coral,
    },
    {
      left: 334,
      top: 420,
      width: 232,
      height: 126,
      label: "End-to-end demo",
      value: "Pass",
      note: "One prepared dataset, no manual DB edits",
      labelColor: COLORS.amber,
    },
  ];

  kpis.forEach((kpi, idx) => {
    addMetricTile(slide, {
      ...kpi,
      fill: idx % 2 === 0 ? COLORS.darkSurface : COLORS.darkSurface2,
      line: { style: "solid", fill: COLORS.darkLine, width: 1 },
      valueColor: COLORS.darkText,
      noteColor: COLORS.darkMuted,
      shadow: "shadow-sm",
      name: `evaluation-kpi-${idx + 1}`,
    });
  });

  panel(slide, {
    left: 604,
    top: 274,
    width: 520,
    height: 272,
    fill: COLORS.darkSurface,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "evaluation-ladder-card",
  });
  textBox(slide, {
    left: 632,
    top: 304,
    width: 160,
    height: 18,
    text: "EVALUATION LADDER",
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: COLORS.darkMuted,
    name: "evaluation-ladder-kicker",
  });
  const ladder = [
    "Baseline comparison using TF-IDF + classical models",
    "Final transformer comparison on the same split",
    "Error analysis on false positives and false negatives",
    "Network sanity checks for communities and influencers",
    "One faculty-friendly narrative case study",
  ];
  ladder.forEach((step, stepIndex) => {
    ellipse(slide, {
      left: 634,
      top: 338 + stepIndex * 40,
      width: 18,
      height: 18,
      fill: stepIndex === 4 ? COLORS.amber : COLORS.darkSurface2,
      line: {
        style: "solid",
        fill: stepIndex === 4 ? COLORS.amber : COLORS.darkLine,
        width: 1,
      },
      name: `evaluation-step-node-${stepIndex + 1}`,
    });
    textBox(slide, {
      left: 664,
      top: 334 + stepIndex * 40,
      width: 420,
      height: 24,
      text: step,
      fontSize: 16,
      typeface: FONTS.body,
      color: COLORS.darkText,
      lineSpacing: 1.06,
      name: `evaluation-step-text-${stepIndex + 1}`,
    });
    if (stepIndex < ladder.length - 1) {
      lineRect(slide, {
        left: 642,
        top: 356 + stepIndex * 40,
        width: 2,
        height: 26,
        fill: COLORS.darkLine,
        name: `evaluation-step-line-${stepIndex + 1}`,
      });
    }
  });

  footer(slide, index, total, "Targets and validation path come from the current project brief", true);
}

function slide12(slide, index, total) {
  slide.background.fill = LIGHT_BG;
  ambientLightDecoration(slide);

  addTitleBlock(slide, {
    kicker: "execution plan",
    left: PAGE.left,
    top: 70,
    width: 556,
    height: 120,
    title: "A 14-week roadmap keeps modeling, graph analysis, and integration in balance.",
    subtitle:
      "The roadmap stays realistic by sequencing foundations first, then models, then graph work, and only then integration and polish.",
    subtitleTopOffset: 146,
    subtitleHeight: 60,
    subtitleSize: 18,
    dark: false,
    accent: COLORS.mint,
    name: "roadmap-title",
  });

  panel(slide, {
    left: 82,
    top: 250,
    width: 1040,
    height: 174,
    fill: COLORS.lightSurface,
    line: { style: "solid", fill: COLORS.line, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "roadmap-card",
  });

  const timelineStart = 120;
  const segmentWidth = 62;
  for (let week = 0; week < 14; week += 1) {
    panel(slide, {
      left: timelineStart + week * segmentWidth,
      top: 304,
      width: 52,
      height: 32,
      fill: week < 2 ? COLORS.greenSoft : week < 6 ? COLORS.blueSoft : week < 10 ? COLORS.lightSoft : COLORS.lightMuted,
      line: { style: "solid", fill: COLORS.line, width: 1 },
      borderRadius: "rounded-xl",
      name: `timeline-week-${week + 1}`,
    });
    textBox(slide, {
      left: timelineStart + week * segmentWidth,
      top: 314,
      width: 52,
      height: 12,
      text: `W${week + 1}`,
      fontSize: 10,
      bold: true,
      typeface: FONTS.mono,
      align: "center",
      color: COLORS.ink,
      name: `timeline-week-label-${week + 1}`,
    });
  }
  const phases = [
    { left: timelineStart, width: 124, top: 356, fill: COLORS.greenSoft, title: "Scope + ethics" },
    { left: timelineStart + 124, width: 124, top: 356, fill: COLORS.blueSoft, title: "Import + preprocessing" },
    { left: timelineStart + 248, width: 124, top: 356, fill: COLORS.blueSoft, title: "Baselines + transformer" },
    { left: timelineStart + 372, width: 124, top: 356, fill: COLORS.lightSoft, title: "Indicator tags" },
    { left: timelineStart + 496, width: 124, top: 356, fill: COLORS.lightSoft, title: "Graph + communities" },
    { left: timelineStart + 620, width: 124, top: 356, fill: COLORS.lightMuted, title: "Dashboard + API" },
    { left: timelineStart + 744, width: 124, top: 356, fill: COLORS.lightMuted, title: "Evaluation + viva" },
  ];
  phases.forEach((phase, idx) => {
    panel(slide, {
      left: phase.left,
      top: phase.top,
      width: phase.width - 6,
      height: 34,
      fill: phase.fill,
      line: { style: "solid", fill: COLORS.line, width: 1 },
      borderRadius: "rounded-xl",
      name: `timeline-phase-${idx + 1}`,
    });
    textBox(slide, {
      left: phase.left + 8,
      top: phase.top + 10,
      width: phase.width - 22,
      height: 12,
      text: phase.title,
      fontSize: 10,
      bold: true,
      typeface: FONTS.mono,
      align: "center",
      color: COLORS.inkSoft,
      name: `timeline-phase-label-${idx + 1}`,
    });
  });

  panel(slide, {
    left: 82,
    top: 456,
    width: 496,
    height: 156,
    fill: COLORS.lightSurface,
    line: { style: "solid", fill: COLORS.line, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "roles-card",
  });
  textBox(slide, {
    left: 108,
    top: 484,
    width: 180,
    height: 18,
    text: "TEAM ROLES",
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: COLORS.inkSoft,
    name: "roles-kicker",
  });
  bulletBox(slide, {
    left: 108,
    top: 518,
    width: 436,
    height: 88,
    items: [
      "Syed Abbas: coordination, backend integration, final assembly",
      "Rizee P J: NLP pipeline, baselines, transformer, tagging",
      "Dhritiman: graph analytics, communities, influence logic",
      "Sayam Jain: dashboard, visualization polish, presentation support",
    ],
    fontSize: 15,
    color: COLORS.ink,
    typeface: FONTS.body,
    lineSpacing: 1.12,
    name: "roles-bullets",
  });

  panel(slide, {
    left: 606,
    top: 456,
    width: 516,
    height: 156,
    fill: COLORS.lightSurface,
    line: { style: "solid", fill: COLORS.line, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "deliverables-card",
  });
  textBox(slide, {
    left: 632,
    top: 484,
    width: 220,
    height: 18,
    text: "EXPECTED DELIVERABLES",
    fontSize: 11,
    bold: true,
    typeface: FONTS.mono,
    color: COLORS.inkSoft,
    name: "deliverables-kicker",
  });
  bulletBox(slide, {
    left: 632,
    top: 518,
    width: 454,
    height: 88,
    items: [
      "Working prototype on one prepared dataset snapshot",
      "Evaluation tables and at least one qualitative case study",
      "Dashboard screenshots plus final report and PPT",
      "A clear viva narrative tied back to web mining techniques",
    ],
    fontSize: 15,
    color: COLORS.ink,
    typeface: FONTS.body,
    lineSpacing: 1.12,
    name: "deliverables-bullets",
  });

  footer(slide, index, total, "Timeline and ownership come directly from the current team plan", false);
}

function slide13(slide, index, total) {
  slide.background.fill = DARK_BG;
  ambientDarkDecoration(slide);

  addTitleBlock(slide, {
    kicker: "limits and future work",
    left: PAGE.left,
    top: 70,
    width: 580,
    height: 120,
    title: "Careful limits keep the project academically useful and defensible.",
    subtitle:
      "The closing slide makes it explicit that the proposal is a decision-support prototype, not a clinical or real-time product.",
    subtitleTopOffset: 148,
    subtitleHeight: 60,
    subtitleSize: 18,
    dark: true,
    accent: COLORS.coral,
    name: "limits-title",
  });

  panel(slide, {
    left: 82,
    top: 264,
    width: 468,
    height: 274,
    fill: COLORS.darkSurface,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "limits-card",
  });
  kicker(slide, "limits", 108, 292, true, COLORS.coral);
  bulletBox(slide, {
    left: 108,
    top: 334,
    width: 404,
    height: 170,
    items: [
      "Not a diagnostic or clinical decision system.",
      "No real-time crawling or streaming in the first version.",
      "Reddit-only support for consistency and feasibility.",
      "Emotion diffusion is framed as an association proxy, not causal spread.",
    ],
    fontSize: 17,
    color: COLORS.darkText,
    typeface: FONTS.body,
    lineSpacing: 1.14,
    name: "limits-bullets",
  });

  panel(slide, {
    left: 574,
    top: 264,
    width: 548,
    height: 274,
    fill: COLORS.darkSurface2,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    borderRadius: "rounded-3xl",
    shadow: "shadow-sm",
    name: "future-card",
  });
  kicker(slide, "future work", 600, 292, true, COLORS.mint);
  bulletBox(slide, {
    left: 600,
    top: 334,
    width: 486,
    height: 170,
    items: [
      "Live crawling or monitored social streams after the prototype stabilizes.",
      "Ontology-based enrichment and stronger semantic web support.",
      "Temporal graph models for community evolution over time.",
      "Multi-platform data and clinician-informed validation workflows.",
    ],
    fontSize: 17,
    color: COLORS.darkText,
    typeface: FONTS.body,
    lineSpacing: 1.14,
    name: "future-bullets",
  });

  panel(slide, {
    left: 82,
    top: 566,
    width: 1040,
    height: 76,
    fill: COLORS.darkSurface,
    line: { style: "solid", fill: COLORS.darkLine, width: 1 },
    borderRadius: "rounded-2xl",
    name: "closing-strip",
  });
  textBox(slide, {
    left: 114,
    top: 590,
    width: 976,
    height: 28,
    text: "The proposal is intentionally narrow enough to build, but rich enough to demonstrate the full web mining pipeline.",
    fontSize: 22,
    bold: true,
    typeface: FONTS.title,
    color: COLORS.darkText,
    align: "center",
    lineSpacing: 0.98,
    name: "closing-statement",
  });

  footer(slide, index, total, "Closing position: research prototype and proposal, not a finished product", true);
}

async function writeTextFile(filePath, contents) {
  await fs.mkdir(path.dirname(filePath), { recursive: true });
  await fs.writeFile(filePath, `${contents.trim()}\n`, "utf8");
}

function sourceNotesText() {
  return `
Source Notes

1. Team project plan
- Source type: user-provided document
- Title: Project Plan: Mental Health Risk Detection and Social Influence Analysis Platform
- Source path: /Users/syed/.codex/attachments/6d5ee66a-daef-4f82-ac66-4217ffcd33f1/pasted-text.txt
- Access date: 2026-06-16
- Used for: scope, technical stack, API plan, dashboard pages, milestones, evaluation thresholds, team roles

2. Course syllabus
- Source type: user-provided PDF
- Title: CSI3033 Web Mining and Social Network Analysis syllabus
- Source path: /Users/syed/Library/Mobile Documents/com~apple~CloudDocs/Downloads/COURSE MATERIALS /web mining/ syl.pdf
- Access date: 2026-06-16
- Used for: internal method alignment only; not shown directly in the final deck narrative

3. Planned public datasets
- Source type: proposed external benchmark families named in the project brief
- Candidate names referenced in deck: SMHD, Dreaddit, eRisk-style data
- Note: the deck treats these as proposed datasets only; no external retrieval was performed in this build

Deck provenance notes
- This deck is a proposal presentation, not an implementation report.
- No empirical results, screenshots, or live metrics are claimed in the slides.
- Numeric targets shown in evaluation slides are planned acceptance thresholds from the current project brief.
`;
}

function slidePlanText() {
  return `
Slide Plan

Deck mode
- create

Audience
- faculty / course evaluator

Design system
- Format: 1280 x 720
- Primary backgrounds: deep ink gradient for thesis / methods slides, warm paper gradient for planning / explanation slides
- Palette: ink #0f2232, mint #76e6b3, aqua #78c8ff, amber #ffbf69, coral #ff7a59, neutral paper #f5efe6
- Typography: Aptos Display for titles, Aptos for body, Aptos Mono for labels / page markers
- Look and feel: editorial academic-tech, asymmetric layouts, no generic bullet-only slides, no heavy template card grid repetition

Narrative spine
1. Cover: project title and core pillars
2. Project introduction: what the system is and why it matters
3. Implementation scope: everything planned in the build
4. Data strategy: public benchmarks, ethics, no live crawler
5. Content mining: preprocessing, TF-IDF/VSM, baselines, transformer
6. Model roles: risk, sentiment, indicator categories
7. Network mining: communities, bridge users, PageRank, HITS
8. Architecture: end-to-end pipeline and planned stack
9. Evaluation: thresholds, baselines, and expected demo evidence
`;
}

function initialQaText(finalPptx, slideCount) {
  return `
Visual QA

Mechanical
- PPTX exists and is non-empty: pending review
- Expected slide count: ${slideCount}
- Every final slide rendered: yes
- Contact sheet or montage reviewed: pending review
- Layout JSON reviewed when available: yes
- Intended fonts present in exported PPTX XML: pending review
- slide-plan.txt or edit-plan.txt reviewed: yes
- source-notes.txt reviewed: yes
- Accepted runtime/export caveats: none yet

Deck-Level
- Title-only storyline makes sense: pending review
- One coherent grid, margin, footer, and page-marker system: pending review
- Repeated slide types use consistent spacing and hierarchy: pending review
- Slide rhythm varies for real page-function reasons: pending review

Issue Ledger
| Issue | Slide(s) | Severity | Fix path | Status |
|---|---:|---|---|---|
|  |  |  |  |  |

Final Decision
- Pass/fail: pending review
- QA ledger saved as ${path.dirname(finalPptx)}
- Remaining compromises to disclose: none recorded yet
`;
}

async function createDeck() {
  const args = parseArgs(process.argv.slice(2));
  const threadId = process.env.CODEX_THREAD_ID || `manual-${timestampSlug()}`;
  const taskSlug = "mental-health-webmining-proposal-modern";
  const workspace =
    args.workspace || path.join(os.tmpdir(), "codex-presentations", threadId, taskSlug);
  const outputPath =
    args.output ||
    path.resolve(
      "outputs/mental-health-risk-detection-web-mining-social-network-analysis-proposal.pptx",
    );

  const tmpDir = path.join(workspace, "tmp");
  const previewDir = path.join(tmpDir, "preview");
  const layoutDir = path.join(tmpDir, "layout");
  const qaDir = path.join(tmpDir, "qa");
  const slidePlanPath = path.join(tmpDir, "slide-plan.txt");
  const sourceNotesPath = path.join(tmpDir, "source-notes.txt");
  const qaPath = path.join(qaDir, "visual-qa.txt");

  await fs.mkdir(previewDir, { recursive: true });
  await fs.mkdir(layoutDir, { recursive: true });
  await fs.mkdir(qaDir, { recursive: true });
  await fs.mkdir(path.dirname(outputPath), { recursive: true });

  await writeTextFile(slidePlanPath, slidePlanText());
  await writeTextFile(sourceNotesPath, sourceNotesText());

  await ensureArtifactToolWorkspace(workspace);
  const artifact = await importArtifactTool(workspace);
  const { Presentation, PresentationFile } = artifact;

  const presentation = Presentation.create({ slideSize: SLIDE_SIZE });
  const slideBuilders = [
    slide01,
    slide02,
    slide04,
    slide05,
    slide06,
    slide07,
    slide08,
    slide09,
    slide11,
  ];

  for (let index = 0; index < slideBuilders.length; index += 1) {
    const slide = presentation.slides.add();
    slideBuilders[index](slide, index + 1, slideBuilders.length);
  }

  for (const [index, slide] of presentation.slides.items.entries()) {
    const stem = `slide-${String(index + 1).padStart(2, "0")}`;
    const png = await presentation.export({ slide, format: "png", scale: 1 });
    await saveBlobToFile(png, path.join(previewDir, `${stem}.png`));
    const layout = await slide.export({ format: "layout" });
    await fs.writeFile(path.join(layoutDir, `${stem}.layout.json`), await layout.text(), "utf8");
  }

  const montage = await presentation.export({ format: "webp", montage: true, scale: 1 });
  await saveBlobToFile(montage, path.join(previewDir, "deck-montage.webp"));

  const contactSheetArgs = [
    CONTACT_SHEET_SCRIPT,
    ...Array.from({ length: slideBuilders.length }, (_, index) =>
      path.join(previewDir, `slide-${String(index + 1).padStart(2, "0")}.png`),
    ),
    "--output",
    path.join(previewDir, "contact-sheet.png"),
    "--cols",
    "3",
  ];
  spawnSync(PYTHON_BIN, contactSheetArgs, { stdio: "inherit" });

  const pptx = await PresentationFile.exportPptx(presentation);
  await pptx.save(outputPath);
  await fs.rm(`${outputPath}.inspect.ndjson`, { force: true });

  await writeTextFile(qaPath, initialQaText(outputPath, slideBuilders.length));

  return {
    outputPath,
    workspace,
    previewDir,
    qaPath,
    slideCount: slideBuilders.length,
  };
}

createDeck()
  .then((result) => {
    console.log(JSON.stringify(result, null, 2));
  })
  .catch((error) => {
    console.error(error);
    process.exitCode = 1;
  });
