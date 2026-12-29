"use strict";

/**
 * Add a scientific chart or reconstructed plot using native shapes/charts.
 * Image-derived charts are rejected here so callers keep the original image.
 * @param {object} pptx PptxGenJS instance.
 * @param {object} slide Slide instance.
 * @param {object} chart Chart spec from presentation JSON.
 * @param {object} box Placement box.
 * @param {object} theme Theme colors.
 * @param {object} fonts Resolved fonts.
 */
function addScientificChart(pptx, slide, chart, box, theme, fonts) {
  const type = chart.chart_type;
  if (chart.origin === "image_derived") {
    slide.addText("Image-derived figure: original image retained; values were not digitized.", {
      x: box.x,
      y: box.y,
      w: box.w,
      h: 0.4,
      fontFace: fonts.latin,
      fontSize: 12,
      color: theme.muted,
    });
    return;
  }
  if (type === "bar" || type === "line" || type === "scatter") {
    const series = (chart.series || []).map((item) => ({
      name: item.name || "series",
      labels: chart.categories || item.labels || [],
      values: item.values || [],
    }));
    if (type === "scatter") {
      const points = chart.points || [];
      const scatterSeries = [
        {
          name: (chart.series && chart.series[0] && chart.series[0].name) || "points",
          values: points.map((pt) => pt.x),
        },
        {
          name: "y",
          values: points.map((pt) => pt.y),
        },
      ];
      slide.addChart(pptx.charts.SCATTER, scatterSeries, {
        x: box.x,
        y: box.y,
        w: box.w,
        h: box.h,
        showLegend: false,
        chartColors: [theme.accent],
      });
      return;
    }
    slide.addChart(type === "line" ? pptx.charts.LINE : pptx.charts.BAR, series, {
      x: box.x,
      y: box.y,
      w: box.w,
      h: box.h,
      showLegend: series.length > 1,
      chartColors: [theme.accent, "64748B", "0F766E"],
      showValue: false,
    });
    return;
  }
  if (type === "heatmap") {
    addHeatmap(slide, chart, box, theme, fonts);
    return;
  }
  if (type === "forest") {
    addForest(slide, chart, box, theme, fonts);
    return;
  }
  if (type === "box") {
    addBoxPlot(slide, chart, box, theme, fonts);
    return;
  }
  if (type === "kaplan-meier") {
    const rows = chart.rows || [];
    const series = [
      {
        name: "survival",
        labels: rows.map((row) => String(row.time)),
        values: rows.map((row) => Number(row.survival)),
      },
    ];
    slide.addChart(pptx.charts.LINE, series, {
      x: box.x,
      y: box.y,
      w: box.w,
      h: box.h,
      chartColors: [theme.accent],
      showLegend: false,
    });
    return;
  }
  slide.addText(`Unsupported chart type: ${type}`, {
    x: box.x,
    y: box.y,
    w: box.w,
    h: 0.4,
    fontFace: fonts.latin,
    fontSize: 14,
    color: theme.body,
  });
}

/**
 * Draw a heatmap with table cells. Values must come from source data.
 */
function addHeatmap(slide, chart, box, theme, fonts) {
  const rows = chart.rows || [];
  if (!rows.length) return;
  const headers = Object.keys(rows[0]);
  const table = [
    headers.map((header) => ({
      text: String(header),
      options: { fill: { color: theme.accent }, color: "FFFFFF", bold: true },
    })),
  ];
  const numeric = [];
  rows.forEach((row) => {
    headers.forEach((header) => {
      const value = Number(row[header]);
      if (!Number.isNaN(value)) numeric.push(value);
    });
  });
  const min = Math.min(...numeric, 0);
  const max = Math.max(...numeric, 1);
  rows.forEach((row) => {
    table.push(
      headers.map((header) => {
        const raw = row[header];
        const value = Number(raw);
        let fill = "FFFFFF";
        if (!Number.isNaN(value) && max !== min) {
          const t = (value - min) / (max - min);
          const shade = Math.round(255 - t * 120)
            .toString(16)
            .padStart(2, "0");
          fill = `${shade}${shade}FF`;
        }
        return { text: String(raw), options: { fill: { color: fill }, color: theme.body } };
      })
    );
  });
  slide.addTable(table, {
    x: box.x,
    y: box.y,
    w: box.w,
    h: box.h,
    fontFace: fonts.latin,
    fontSize: 11,
    border: [{ pt: 0.5, color: "CBD5E1" }],
    valign: "middle",
  });
}

/**
 * Reconstruct a forest plot from estimate and CI values.
 */
function addForest(slide, chart, box, theme, fonts) {
  const rows = chart.rows || [];
  const values = rows.flatMap((row) => [Number(row.low), Number(row.high), Number(row.estimate)]);
  const min = Math.min(...values, 0);
  const max = Math.max(...values, 1);
  const plotX = box.x + 2.2;
  const plotW = box.w - 2.4;
  rows.forEach((row, index) => {
    const y = box.y + 0.2 + index * 0.42;
    slide.addText(String(row.label || `study ${index + 1}`), {
      x: box.x,
      y,
      w: 2.1,
      h: 0.32,
      fontFace: fonts.latin,
      fontSize: 12,
      color: theme.body,
    });
    const scale = (value) => plotX + ((Number(value) - min) / (max - min || 1)) * plotW;
    slide.addShape("line", {
      x: scale(row.low),
      y: y + 0.14,
      w: Math.max(0.05, scale(row.high) - scale(row.low)),
      h: 0,
      line: { color: theme.accent, width: 1.5 },
    });
    slide.addShape("rect", {
      x: scale(row.estimate) - 0.06,
      y: y + 0.08,
      w: 0.12,
      h: 0.12,
      fill: { color: theme.accent },
    });
  });
}

/**
 * Reconstruct a box plot from quartile summaries.
 */
function addBoxPlot(slide, chart, box, theme, fonts) {
  const rows = chart.rows || [];
  rows.forEach((row, index) => {
    const x = box.x + 0.4 + index * 1.6;
    const q1 = Number(row.q1);
    const q3 = Number(row.q3);
    const median = Number(row.median);
    const min = Number(row.min);
    const max = Number(row.max);
    const top = box.y + 0.3;
    const height = box.h - 0.8;
    const all = [min, q1, median, q3, max];
    const lo = Math.min(...all);
    const hi = Math.max(...all);
    const yOf = (value) => top + ((hi - value) / (hi - lo || 1)) * height;
    slide.addShape("line", {
      x: x + 0.35,
      y: yOf(max),
      w: 0,
      h: Math.max(0.05, yOf(min) - yOf(max)),
      line: { color: theme.muted, width: 1.25 },
    });
    slide.addShape("rect", {
      x,
      y: yOf(q3),
      w: 0.7,
      h: Math.max(0.08, yOf(q1) - yOf(q3)),
      fill: { color: theme.bar },
      line: { color: theme.accent, width: 1.25 },
    });
    slide.addShape("line", {
      x,
      y: yOf(median),
      w: 0.7,
      h: 0,
      line: { color: theme.accent, width: 1.75 },
    });
    slide.addText(String(row.label || `g${index + 1}`), {
      x: x - 0.1,
      y: box.y + box.h - 0.35,
      w: 0.9,
      h: 0.3,
      fontFace: fonts.latin,
      fontSize: 12,
      align: "center",
      color: theme.body,
    });
  });
}

module.exports = { addScientificChart };
