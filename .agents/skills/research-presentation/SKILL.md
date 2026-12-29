---
name: research-presentation
description: >-
  Generate evidence-grounded academic PowerPoint presentations from papers,
  data, and research notes. Plan scenario-specific narratives, keep claims
  traceable to sources, write speaker notes into the PPTX, and run content,
  evidence, structural, and layout QA. Never invent scientific information,
  never digitize numbers from figure pixels, and never overwrite user files.
---

# research-presentation · 科研演示文稿

**成熟度**：Draft（工作流、提取脚本、JSON 中间层、PPTX 渲染、证据台账与合成测试已建立；真实论文与大规模视觉评测待完成）  
**定位**：Evidence-grounded Academic Presentation Generation / 基于科研证据的学术演示文稿生成与质量审计  
**品牌**：ScholarlyOps（本 Skill 可独立安装；不依赖仓库其他文件）  
**输出默认**：新目录中的可编辑 PPTX 与配套报告；默认不覆盖用户文件

科研 PPT 不是普通商业 PPT。视觉效果不得改写科学事实、统计结果、实验图片或研究结论。

## 何时使用

用户要把论文、研究数据、文献、实验结果或研究报告，做成可编辑、可追溯、可复查的学术演示文稿时。

典型请求：

- Generate an academic presentation from this research paper.
- Create a journal club presentation with critical appraisal.
- Create a research progress presentation using my experimental results.

## 不负责

- 编造样本量、数值、单位、P 值、置信区间、效应量或引用
- 把作者解释写成客观事实
- 把相关关系写成因果关系
- 根据图片像素估计不存在的精确数值
- 重新生成实验图片并冒充原始图
- 在未执行 LibreOffice 渲染时声称视觉 QA 已通过
- 静默覆盖用户已经手工修改的 PPTX

## 核心原则

1. Evidence before design.
2. Scientific accuracy before visual polish.
3. Storytelling before decoration.
4. Editable output before static images.
5. Verification before delivery.
6. Never invent scientific information.

## 运行依赖

- Python 3.10+（标准库提取、规划、QA）
- Node.js 18+ 与本目录 `npm install`（`pptxgenjs` 生成可编辑 PPTX）
- 可选：LibreOffice（PDF 预览 / 渲染检查）
- 可选：Tesseract（扫描 PDF 的 OCR 回退）

缺少 Node.js 或 `pptxgenjs` 时，必须报告错误，不得假装已经生成 PPTX。  
缺少 LibreOffice 时，必须把渲染与视觉 QA 标记为 `not_executed`。  
缺少 Tesseract 且 PDF 为扫描件时，必须报告 `ocr_unavailable`。

在本 Skill 安装目录执行：

```bash
npm install
python scripts/run_pipeline.py --input <file-or-dir> --outdir <new-output-dir>
```

## 工作流程

按阶段执行。长规范见 `references/`。

1. **Source Ingestion**：读取 PDF / DOCX / Markdown / TXT / XLSX / CSV / PNG / JPG / JPEG / SVG / 已有 PPTX。读失败必须明确报告。PDF 区分 `native` / `scanned` / `mixed`。见 [references/ingestion.md](references/ingestion.md)。
2. **Research Understanding**：识别背景、缺口、问题、假设、设计、方法、结果、讨论、局限与结论。作者解释 ≠ 客观事实。
3. **Evidence Extraction**：写入证据台账，使用 `SRC-` / `EVD-` / `CLM-` / `SLD-` / `AUD-`。`verified` 仅表示已在所给材料中定位，不等于独立科学验证。见 [references/evidence.md](references/evidence.md)。
4. **Presentation Planning**：用户未指定场景时自动判断，并告知默认场景。先生成 Ghost Deck，再做结构检查。用户要求直接生成时，可跳过人工确认，但不能跳过内部结构检查。见 [references/scenarios.md](references/scenarios.md)。
5. **Slide Storyboarding**：一页一个信息中心；标题尽量表达结论；保留科学限定词。
6. **Visual Authoring**：只通过受 Schema 约束的 JSON 与固定布局渲染，禁止让模型随意决定坐标。公式在本版使用可编辑文本，不声称原生 OMML。原始论文图优先提取保留。
7. **Automated QA**：L1 内容、L2 科学、L3 结构、L4 版式估计、L5 人工清单。最多自动修复两轮。PPTX 生成成功 ≠ QA 通过。见 [references/qa.md](references/qa.md)。
8. **Delivery**：输出 PPTX、大纲、备注、证据台账、QA 报告、接触印相/大纲、source JSON；LibreOffice 可用时另附 PDF 预览。见 [references/delivery.md](references/delivery.md)。

## 场景

支持且必须使用不同叙事结构：

- `journal-club`
- `group-meeting`
- `conference`
- `proposal`
- `progress`
- `thesis-defense`
- `grant`

细节见 [references/scenarios.md](references/scenarios.md)。

## 与其他 ScholarlyOps Skill 的关系

本 Skill 可独立工作。若用户另外提供了研究上下文、检索策略、证据约束文稿、审计报告或审稿追踪，可通过适配器读取这些**用户文件**，不得把其他 Skill 目录当作运行时依赖。见 [references/adapters.md](references/adapters.md)。

## 人工修改保护

更新已生成的 PPTX 前，比较原始生成稿与用户文件哈希。若检测到手工修改，保留原文件并输出新版本，报告潜在冲突。第一版不自动合并手工改动。见 [references/edit-protection.md](references/edit-protection.md)。

## 输出契约

成功交付至少包括：

1. 可编辑 `presentation.pptx`
2. `slide_outline.md`
3. `speaker_notes.md`（同时写入 PPTX 备注）
4. `evidence_ledger.json`
5. `qa_report.json`
6. 接触印相或诚实降级说明
7. `source.json`
8. 可选 PDF 预览

隐藏备用页必须在 JSON 与 PPTX 中标记 `hidden`，且不得混入正式演讲页。

## 限制

见 [references/limitations.md](references/limitations.md)。合成示例中的数据必须标明 synthetic，不得伪装成真实科研结果。
