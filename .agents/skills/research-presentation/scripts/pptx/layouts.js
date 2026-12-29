"use strict";

const fs = require("fs");
const { addScientificChart } = require("./charts");

const FRAME = {
  w: 13.333,
  h: 7.5,
  mx: 0.5,
  titleY: 0.28,
  contentY: 1.15,
  contentH: 5.35,
  footerY: 7.12,
};

/**
 * Format speaker notes stored in the PPTX notes pane.
 * @param {object} notes Speaker note object.
 * @returns {string} Notes text.
 */
function formatNotes(notes) {
  if (!notes) return "";
  if (typeof notes === "string") return notes;
  return [
    `Goal: ${notes.goal || ""}`,
    `Script: ${notes.script || ""}`,
    `Caveats: ${notes.caveats || ""}`,
    `Sources: ${notes.sources || ""}`,
    `Emphasize: ${notes.emphasize || ""}`,
    `From previous: ${notes.transition_prev || ""}`,
    `To next: ${notes.transition_next || ""}`,
  ].join("\n");
}

function addFooter(slide, spec, theme, fonts, pageLabel) {
  slide.addText(`${spec.slide_id}  ·  ${pageLabel}`, {
    x: FRAME.mx,
    y: FRAME.footerY,
    w: 8.5,
    h: 0.24,
    fontFace: fonts.latin,
    fontSize: 10,
    color: theme.muted,
  });
  const refs = (spec.evidence_ids || []).slice(0, 4).join(", ");
  if (refs) {
    slide.addText(refs, {
      x: 8.4,
      y: FRAME.footerY,
      w: 4.4,
      h: 0.24,
      fontFace: fonts.latin,
      fontSize: 10,
      color: theme.muted,
      align: "right",
    });
  }
}

function addTitleBar(slide, spec, theme, fonts) {
  slide.addShape("rect", {
    x: 0,
    y: 0,
    w: 0.12,
    h: FRAME.h,
    fill: { color: theme.accent },
  });
  slide.addText(spec.title || "", {
    x: FRAME.mx,
    y: FRAME.titleY,
    w: 12.3,
    h: 0.62,
    fontFace: fonts.latin,
    fontSize: 24,
    bold: true,
    color: theme.title,
    margin: 0,
  });
}

function bullets(spec) {
  const items = [];
  (spec.key_content || []).forEach((text) => items.push(String(text)));
  (spec.text_blocks || []).forEach((block) => {
    if (block && block.text && !items.includes(block.text)) items.push(block.text);
  });
  if (spec.takeaway && !items.includes(spec.takeaway)) items.unshift(spec.takeaway);
  return items.slice(0, 6);
}

function addBulletBlock(slide, spec, theme, fonts, box) {
  const items = bullets(spec);
  slide.addText(
    items.map((text) => ({ text, options: { bullet: false, breakLine: true } })),
    {
      x: box.x,
      y: box.y,
      w: box.w,
      h: box.h,
      fontFace: fonts.latin,
      fontSize: 16,
      color: theme.body,
      valign: "top",
    }
  );
}

function addTable(slide, table, box, theme, fonts) {
  if (!table) return;
  const rows = [
    (table.headers || []).map((cell) => ({
      text: String(cell),
      options: { fill: { color: theme.accent }, color: "FFFFFF", bold: true },
    })),
    ...(table.rows || []).map((row) =>
      row.map((cell) => ({ text: String(cell), options: { color: theme.body } }))
    ),
  ];
  slide.addTable(rows, {
    x: box.x,
    y: box.y,
    w: box.w,
    h: box.h,
    fontFace: fonts.latin,
    fontSize: 12,
    border: [{ pt: 0.5, color: "CBD5E1" }],
    valign: "middle",
  });
}

function addImages(slide, images, box) {
  (images || []).forEach((image, index) => {
    if (!image.path || !fs.existsSync(image.path)) return;
    const width = images.length > 1 ? box.w / images.length - 0.15 : box.w;
    slide.addImage({
      path: image.path,
      x: box.x + index * (width + 0.15),
      y: box.y,
      w: width,
      h: box.h - 0.35,
    });
    if (image.caption) {
      slide.addText(`${image.caption} [${image.origin}]`, {
        x: box.x + index * (width + 0.15),
        y: box.y + box.h - 0.32,
        w: width,
        h: 0.28,
        fontSize: 11,
        color: "475569",
      });
    }
  });
}

function addDiagram(slide, diagram, box, theme, fonts) {
  const nodes = (diagram && diagram.nodes) || [];
  if (!nodes.length) return;
  const gap = 0.18;
  const width = Math.min(2.1, (box.w - gap * (nodes.length - 1)) / nodes.length);
  nodes.forEach((node, index) => {
    const x = box.x + index * (width + gap);
    slide.addShape("roundRect", {
      x,
      y: box.y + 1.6,
      w: width,
      h: 0.9,
      fill: { color: theme.bar },
      line: { color: theme.accent, width: 1.25 },
    });
    slide.addText(String(node), {
      x,
      y: box.y + 1.75,
      w: width,
      h: 0.6,
      align: "center",
      fontFace: fonts.latin,
      fontSize: 13,
      color: theme.title,
    });
    if (index < nodes.length - 1) {
      slide.addShape("rightArrow", {
        x: x + width + 0.02,
        y: box.y + 1.9,
        w: Math.max(0.12, gap - 0.04),
        h: 0.22,
        fill: { color: theme.accent },
      });
    }
  });
}

/**
 * Render one slide using a named layout. Coordinates come from the layout
 * system, not from free-form agent placement.
 * @param {object} pptx PptxGenJS instance.
 * @param {object} spec Slide JSON.
 * @param {object} theme Theme.
 * @param {object} fonts Fonts.
 * @param {number} index Visible or absolute index.
 */
function renderSlide(pptx, spec, theme, fonts, index) {
  const slide = pptx.addSlide();
  slide.background = { color: theme.background };
  if (spec.hidden) slide.hidden = true;
  const layout = spec.layout;
  const pageLabel = spec.hidden ? "BACKUP" : String(index);

  if (layout === "title") {
    slide.addShape("rect", {
      x: 0,
      y: 0,
      w: FRAME.w,
      h: FRAME.h,
      fill: { color: theme.background },
    });
    slide.addShape("rect", {
      x: 0,
      y: 0,
      w: 0.18,
      h: FRAME.h,
      fill: { color: theme.accent },
    });
    slide.addText(spec.title || "", {
      x: 0.8,
      y: 2.3,
      w: 11.6,
      h: 1.4,
      fontFace: fonts.latin,
      fontSize: 32,
      bold: true,
      color: theme.title,
    });
    slide.addText(spec.takeaway || "", {
      x: 0.8,
      y: 3.9,
      w: 11.6,
      h: 1.0,
      fontFace: fonts.latin,
      fontSize: 18,
      color: theme.body,
    });
    addFooter(slide, spec, theme, fonts, pageLabel);
    slide.addNotes(formatNotes(spec.speaker_notes));
    return slide;
  }

  if (layout === "section-divider") {
    slide.addShape("rect", {
      x: 0,
      y: 0,
      w: FRAME.w,
      h: FRAME.h,
      fill: { color: theme.accent },
    });
    slide.addText(spec.title || "", {
      x: 0.8,
      y: 3.0,
      w: 11.6,
      h: 1.0,
      fontFace: fonts.latin,
      fontSize: 30,
      bold: true,
      color: "FFFFFF",
    });
    slide.addNotes(formatNotes(spec.speaker_notes));
    return slide;
  }

  addTitleBar(slide, spec, theme, fonts);
  const contentBox = { x: FRAME.mx, y: FRAME.contentY, w: 12.3, h: FRAME.contentH };

  if (layout === "results-chart" && spec.charts && spec.charts[0]) {
    addBulletBlock(slide, spec, theme, fonts, { ...contentBox, h: 1.1 });
    addScientificChart(pptx, slide, spec.charts[0], { x: 0.7, y: 2.3, w: 12.0, h: 4.3 }, theme, fonts);
  } else if (
    (layout === "results-table" || layout === "literature-comparison") &&
    spec.tables &&
    spec.tables[0]
  ) {
    addTable(slide, spec.tables[0], contentBox, theme, fonts);
  } else if (
    (layout === "figure-analysis" || layout === "image-comparison") &&
    spec.images &&
    spec.images.length
  ) {
    addImages(slide, spec.images, { x: 0.6, y: 1.2, w: 7.4, h: 5.2 });
    addBulletBlock(slide, spec, theme, fonts, { x: 8.2, y: 1.3, w: 4.6, h: 5.0 });
  } else if (layout === "workflow" || (spec.diagrams && spec.diagrams[0])) {
    addBulletBlock(slide, spec, theme, fonts, { ...contentBox, h: 1.2 });
    addDiagram(slide, spec.diagrams[0], contentBox, theme, fonts);
  } else if (layout === "qa") {
    slide.addText(spec.takeaway || "Questions", {
      x: 0.8,
      y: 2.8,
      w: 11.6,
      h: 1.2,
      fontFace: fonts.latin,
      fontSize: 28,
      color: theme.title,
      align: "center",
    });
  } else {
    addBulletBlock(slide, spec, theme, fonts, contentBox);
  }

  if (spec.formulas && spec.formulas[0]) {
    slide.addText(spec.formulas[0].text, {
      x: FRAME.mx,
      y: 6.35,
      w: 12.3,
      h: 0.45,
      fontFace: fonts.latin,
      fontSize: 16,
      italic: true,
      color: theme.title,
    });
  }

  addFooter(slide, spec, theme, fonts, pageLabel);
  slide.addNotes(formatNotes(spec.speaker_notes));
  return slide;
}

module.exports = { FRAME, renderSlide, formatNotes };
