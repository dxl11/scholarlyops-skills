"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");

/**
 * Detect whether a font file is likely present on this machine.
 * @param {string} family Font family name.
 * @returns {boolean} True when a matching file is found.
 */
function fontFileExists(family) {
  const needles = {
    Calibri: ["calibri"],
    Cambria: ["cambria"],
    Consolas: ["consola"],
    "Times New Roman": ["times"],
    Arial: ["arial"],
    "Microsoft YaHei": ["msyh", "yahei"],
    SimSun: ["simsun"],
    "Noto Sans CJK SC": ["notosanscjk", "noto sans cjk"],
    "PingFang SC": ["pingfang"],
  };
  const keys = needles[family] || [family.toLowerCase()];
  const dirs = [];
  if (process.platform === "win32") {
    dirs.push(path.join(process.env.WINDIR || "C:\\Windows", "Fonts"));
  } else if (process.platform === "darwin") {
    dirs.push("/Library/Fonts", "/System/Library/Fonts", path.join(os.homedir(), "Library/Fonts"));
  } else {
    dirs.push("/usr/share/fonts", "/usr/local/share/fonts", path.join(os.homedir(), ".fonts"));
  }
  const stack = dirs.filter((dir) => fs.existsSync(dir));
  while (stack.length) {
    const current = stack.pop();
    let entries = [];
    try {
      entries = fs.readdirSync(current, { withFileTypes: true });
    } catch (err) {
      continue;
    }
    for (const entry of entries) {
      const full = path.join(current, entry.name);
      if (entry.isDirectory()) {
        stack.push(full);
        continue;
      }
      const lower = entry.name.toLowerCase();
      if (keys.some((key) => lower.includes(key))) {
        return true;
      }
    }
  }
  return false;
}

/**
 * Resolve latin and CJK fonts with explicit fallbacks.
 * @param {object} theme Theme definition.
 * @returns {{latin: string, cjk: string, fallbacks: string[]}} Font plan.
 */
function resolveFonts(theme) {
  const latinWanted = theme.latin_font || "Calibri";
  const cjkWanted = theme.cjk_font || "Microsoft YaHei";
  const latin = fontFileExists(latinWanted)
    ? latinWanted
    : fontFileExists("Arial")
      ? "Arial"
      : "Times New Roman";
  const cjk = fontFileExists(cjkWanted)
    ? cjkWanted
    : fontFileExists("SimSun")
      ? "SimSun"
      : latin;
  const fallbacks = [];
  if (latin !== latinWanted) fallbacks.push(`${latinWanted}->${latin}`);
  if (cjk !== cjkWanted) fallbacks.push(`${cjkWanted}->${cjk}`);
  return { latin, cjk, fallbacks };
}

module.exports = { fontFileExists, resolveFonts };
