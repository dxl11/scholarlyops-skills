#!/usr/bin/env node
"use strict";

/**
 * Build an editable PPTX from a validated presentation JSON file.
 * Usage:
 *   node scripts/build_presentation.js --input deck.json --output deck.pptx
 */

const fs = require("fs");
const path = require("path");

function loadPptxGen() {
  try {
    return require("pptxgenjs");
  } catch (err) {
    const message = {
      code: "PPTXGENJS_MISSING",
      message:
        "pptxgenjs is not installed. From the skill directory run: npm install",
    };
    console.error(JSON.stringify(message, null, 2));
    process.exit(2);
  }
}

function parseArgs(argv) {
  const args = { input: null, output: null, help: false };
  for (let i = 2; i < argv.length; i += 1) {
    const token = argv[i];
    if (token === "--help" || token === "-h") args.help = true;
    else if (token === "--input") args.input = argv[++i];
    else if (token === "--output") args.output = argv[++i];
  }
  return args;
}

function readJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

async function main() {
  const args = parseArgs(process.argv);
  if (args.help || !args.input || !args.output) {
    console.log(
      "Usage: node scripts/build_presentation.js --input <presentation.json> --output <deck.pptx>"
    );
    process.exit(args.help ? 0 : 1);
  }
  if (fs.existsSync(args.output)) {
    console.error(
      JSON.stringify(
        {
          code: "OVERWRITE_REFUSED",
          message: `Refusing to overwrite existing file: ${args.output}`,
        },
        null,
        2
      )
    );
    process.exit(2);
  }
  const skillRoot = path.resolve(__dirname, "..");
  const themes = readJson(path.join(skillRoot, "assets", "themes.json"));
  const deck = readJson(args.input);
  const themeName = (deck.metadata && deck.metadata.theme) || "academic-minimal";
  const theme = themes[themeName];
  if (!theme) {
    console.error(JSON.stringify({ code: "UNKNOWN_THEME", theme: themeName }, null, 2));
    process.exit(2);
  }
  const { resolveFonts } = require("./pptx/fonts");
  const { renderSlide } = require("./pptx/layouts");
  const fonts = resolveFonts(theme);
  const PptxGenJS = loadPptxGen();
  const pptx = new PptxGenJS();
  pptx.defineLayout({ name: "WIDE_16x9", width: 13.333, height: 7.5 });
  pptx.layout = "WIDE_16x9";
  pptx.author = "ScholarlyOps research-presentation";
  pptx.title = (deck.metadata && deck.metadata.title) || "Research presentation";
  pptx.subject = "Evidence-grounded academic presentation";

  (deck.slides || []).forEach((slide, index) => {
    renderSlide(pptx, slide, theme, fonts, index + 1);
  });

  const outputDir = path.dirname(path.resolve(args.output));
  fs.mkdirSync(outputDir, { recursive: true });
  await pptx.writeFile({ fileName: args.output });
  const report = {
    status: "ok",
    output: args.output,
    slides: (deck.slides || []).length,
    hidden: (deck.slides || []).filter((slide) => slide.hidden).length,
    theme: themeName,
    fonts,
    native_omml: false,
    formula_mode: "editable-text",
  };
  console.log(JSON.stringify(report, null, 2));
}

main().catch((err) => {
  console.error(
    JSON.stringify(
      { code: "BUILD_FAILED", message: String(err && err.stack ? err.stack : err) },
      null,
      2
    )
  );
  process.exit(1);
});
