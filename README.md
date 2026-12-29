<div align="center">

<img src="assets/scholarlyops-logo.jpg" alt="ScholarlyOps" width="260" />

# ScholarlyOps

### 基于科研证据的可扩展 AI 工作流技能集

学术研究工作流 Skills —— 面向大学生、研究生和科研初学者的模块化 Agent Skills 工具包。

[官方网站](https://ailwb.com/) · [中文](README.md) · [English](README_EN.md)

`事实保真` · `证据可追溯` · `修改可审计` · `工作流可测试`

**当前状态：七个 Skill 均为 Draft。** 流程与边界已经写清，并配有本地结构验证与合成评测；尚未达到 Beta / Stable。

</div>

---

**目录**

[项目初心](#项目初心) · [项目定位](#项目定位) · [科研工作流](#科研工作流) · [七个 Skill](#七个-skill) · [Research Presentation](#research-presentation) · [设计原则](#设计原则) · [安装](#安装) · [使用示例](#使用示例) · [项目状态](#项目状态) · [开发与验证](#开发与验证) · [学术诚信](#学术诚信与数据安全) · [贡献与文档](#贡献与文档)

## 项目初心

科研训练里，真正费时的常常不是某一句怎么写，而是如何把一个还没想清楚的想法，逐步变成一项有范围、有材料、有证据、经得起追问的研究。

大学生、研究生和刚开始独立做研究的人，经常会碰到这些具体困难：

- **研究问题还是一团想法。** 有题目，却说不清对象、范围、变量和“这篇研究到底要回答什么”。
- **文献很多，检索却没有策略。** 关键词换来换去，数据库语法容易混用，读过的材料也很难留下可复查的记录。
- **段落写顺了，证据却对不上。** 观点、数据、图表和引用同时出现，但它们之间是否构成可核查的证据链，往往要事后才发现。
- **通用 AI 容易把文字写得更满。** 润色过程中，样本量、单位、相关与因果、结论强度都可能被悄悄改写；看起来合理的引用，也未必经过核验。
- **修改缺少追踪。** 摘要、正文、图注和结论可能互相打架；审稿意见拆开处理后，也很难确认每一条是否真正落地。

这些问题并不说明研究者不够努力。科研本身就有较高的信息组织成本和论证要求。AI 可以降低整理、起草和复查的成本，但前提是它分得清：哪些内容可以整理，哪些表达可以改，哪些判断必须回到证据，哪些决定必须留给作者。

ScholarlyOps 从这里出发。它希望把科研过程中零散、重复、容易出错的环节，整理成可执行、可检查的工作流。它不替代研究者思考，也不替研究者制造证据。

## 项目定位

ScholarlyOps 是一套**模块化、证据导向的 AI Agent Skills 工具包**，不是提示词合集，也不是自动生成论文的工具。

每个 Skill 对应一类具体任务，可以单独安装，也可以按科研阶段组合使用。权威源码位于 [`.agents/skills/`](.agents/skills/)。品牌与元数据以 [`project.json`](project.json) 为准。

它当前覆盖七条工作流：

| 科研阶段 | Skill | 核心任务 |
| --- | --- | --- |
| 研究准备 | [`research-context`](.agents/skills/research-context/) | 整理目标、设计、变量、结果、限制与待核实项 |
| 文献准备 | [`literature-search`](.agents/skills/literature-search/) | 规划问题框架、关键词矩阵、分库检索式与迭代记录 |
| 论文写作 | [`evidence-writing`](.agents/skills/evidence-writing/) | 在证据约束下起草或改写，避免无据拔高结论 |
| 论文审查 | [`manuscript-audit`](.agents/skills/manuscript-audit/) | 检查跨章节一致性与证据风险 |
| 表达校准 | [`defensive-writing-audit`](.agents/skills/defensive-writing-audit/) | 识别不必要的防御性措辞，同时保留科学谨慎 |
| 审稿修改 | [`review-response`](.agents/skills/review-response/) | 拆分审稿意见，并关联修改、证据与回复状态 |
| 学术汇报 | [`research-presentation`](.agents/skills/research-presentation/) | 把论文与数据做成证据可追溯的可编辑学术 PPT |

项目要解决的，不是“让 AI 写得更多”，而是让科研工作中的每一步更容易回到材料、更容易复查、更容易交代改了什么。

## 科研工作流

下图给出一条常见路径。七个 Skill 都可以单独使用；图中的顺序表示衔接关系，不表示每次任务都必须从头跑到尾。示意图仍是加入 `research-presentation` 之前的六 Skill 快照，文字清单以本节表格为准。

<p align="center">
  <img src="assets/readme-workflow-overview.png" alt="ScholarlyOps 科研工作流总览（示意图仍为六 Skill 快照）" width="920" />
</p>

衔接时通常传递这些内容：

- `research-context` → `literature-search` / `evidence-writing`：已确认事实、缺失项与待核实清单
- `literature-search` → `evidence-writing`：检索策略与待核验文献，而不是虚构命中结果
- `evidence-writing` → `manuscript-audit`：带证据标注的草稿或改写稿
- `manuscript-audit` → `defensive-writing-audit` / `review-response`：分级问题、位置与待确认项
- `defensive-writing-audit` → 作者复核：保留项、修改建议与新输出文件
- `review-response` → 作者决定：意见映射、回复草稿与未完成事项
- 上述材料 → `research-presentation`：生成可追溯学术 PPT；若共享文件不存在，该 Skill 仍可独立工作

无论走到哪一步，默认都生成新文件或报告，不覆盖原稿。最终判断权属于研究者。

## 七个 Skill

七个 Skill 使用同一套展示规范：适用场景、主要产出、明确不做的事、与其他模块的关系，以及当前成熟度。全部为 **Draft**。示意图仍是六 Skill 快照。

<p align="center">
  <img src="assets/readme-skill-map.png" alt="Skill 职责与能力边界（示意图仍为六 Skill 快照）" width="920" />
</p>

### 01 · research-context

**研究上下文整理** · Draft

把杂乱笔记、实验记录、数据摘要和文献条目，整理成可审计的研究记录。它区分已知事实、作者解释、合理推论、缺失信息和待核实内容；空字段写 `MISSING`，不补造实验或统计。

| 项 | 说明 |
| --- | --- |
| 适用 | 材料散乱，需要先把研究上下文整理清楚 |
| 产出 | 结构化记录，建议文件名 `research_context_record.md` |
| 不做 | 编造缺失实验；把猜测标成已核实事实 |
| 衔接 | 可为文献检索、证据写作、审计和审稿回复提供共同底稿 |
| 入口 | [`.agents/skills/research-context/`](.agents/skills/research-context/) |

### 02 · literature-search

**文献检索策略规划** · Draft

把模糊选题收成可执行的检索方案：研究问题、概念拆分、同义词矩阵、数据库选择、分库检索式和迭代记录。默认模式是 **Strategy Only**：只生成策略与查询草案，不虚构命中数，也不声称已经完成数据库检索。只有当前环境确实具备检索工具和访问权限时，才进入 Search Assisted。

| 项 | 说明 |
| --- | --- |
| 适用 | 不会选词、不会选库，或需要可复查的检索计划 |
| 产出 | 检索策略草案，建议文件名 `literature_search_strategy.md` |
| 不做 | 虚构命中、题名、DOI；编造已核实的 MeSH / Emtree |
| 衔接 | 为后续阅读和 `evidence-writing` 提供待核验文献线索 |
| 入口 | [`.agents/skills/literature-search/`](.agents/skills/literature-search/) |

PubMed / Scopus / Web of Science / Google Scholar 语法说明属于摘要级核对。正式检索前，仍须对照各库现行帮助页。合成案例见 [`evals/cases/literature-search/`](evals/cases/literature-search/)；本地运行器对这些语义案例会 skip，不记为通过。

### 03 · evidence-writing

**证据约束写作** · Draft

在用户提供的研究上下文、数据和可核验文献范围内起草或改写段落。重要主张尽量绑定证据位置；相关不等于因果，趋势不等于显著，“提示”不等于“证明”。材料不足时标记缺口，不编造数据或文献。

| 项 | 说明 |
| --- | --- |
| 适用 | 需要按证据起草摘要、引言、结果或讨论 |
| 产出 | 新草稿或差异报告，建议文件名 `evidence_draft.md` |
| 不做 | 为文采夸大结论；虚构引用或实验结果 |
| 衔接 | 推荐先有 `research-context`；写完后可交给 `manuscript-audit` |
| 入口 | [`.agents/skills/evidence-writing/`](.agents/skills/evidence-writing/) |

### 04 · manuscript-audit

**论文一致性与证据风险审计** · Draft

检查摘要、正文、图表、补充材料与结论是否互相一致，并按 Critical / Major / Minor / Needs Review 报告风险。本地脚本可检查部分字面数值冲突和单位 token 冲突，并处理格式差与四舍五入容差。脚本输出的是候选问题，不是完整的科研语义审计，也不能替代作者或领域专家判断。

| 项 | 说明 |
| --- | --- |
| 适用 | 投稿前自查，或大改之后核对全文是否对得上 |
| 产出 | 审计报告，建议文件名 `manuscript_audit_report.md` |
| 不做 | 默认覆盖原稿；把无法核查直接写成已确认错误 |
| 衔接 | 可接收写作稿；报告可供 `review-response` 引用 |
| 入口 | [`.agents/skills/manuscript-audit/`](.agents/skills/manuscript-audit/) |

在该 Skill 安装目录中，可运行：

```bash
python scripts/check_numeric_consistency.py --input <file>
python scripts/check_unit_tokens.py --input <file>
```

合成案例见 [`evals/cases/manuscript-audit/`](evals/cases/manuscript-audit/)。

### 05 · defensive-writing-audit

**防御性写作审计** · Draft

识别没有增加信息量的防御性表达，例如不必要的免责声明、同一命题上的叠加缓和、预防性辩解和贡献陈述的自我削弱。它不把 `may` / `might` / `could` / `suggest` 直接当作删除依据，也不为了让文章显得更有信心而强化结论。统计限定、研究设计、样本与时间范围、因果边界、文献边界和真实局限必须保留。

| 项 | 说明 |
| --- | --- |
| 适用 | 论文、段落或审稿回复中出现过多空泛辩解 |
| 产出 | 审计报告或新文本；默认不覆盖原稿 |
| 不做 | 核验引用、复核统计、判断结论是否充分，或判断文本是否由 AI 生成 |
| 衔接 | 证据是否充分看 `evidence-writing`；跨章节一致性看 `manuscript-audit` |
| 入口 | [`.agents/skills/defensive-writing-audit/`](.agents/skills/defensive-writing-audit/) |

需要程序检查时，在该 Skill 安装目录运行：

```bash
python scripts/run_workflow.py --mode Audit --input <file>
```

合成夹具见 [`.agents/skills/defensive-writing-audit/tests/fixtures/cases.json`](.agents/skills/defensive-writing-audit/tests/fixtures/cases.json)。夹具指标只描述封闭合成集，不能宣传为真实稿件准确率。

### 06 · review-response

**审稿意见回复** · Draft

把审稿意见拆成可独立处理的条目，并映射到稿件位置、拟修改内容、证据、回复草稿和状态。状态必须诚实：`not_started`、`in_progress`、`done`、`wont_fix_with_rationale`、`needs_author_decision`。未完成的实验或修改，不能写成已经完成。

| 项 | 说明 |
| --- | --- |
| 适用 | 已收到审稿意见，需要拆分、追踪并起草回复 |
| 产出 | `review_response_tracker.md`，以及可选的回复信草稿 |
| 不做 | 伪造实验、页码、行号或作者未作出的决定 |
| 衔接 | 可引用 `manuscript-audit` 报告和研究上下文 |
| 入口 | [`.agents/skills/review-response/`](.agents/skills/review-response/) |

### 07 · research-presentation

**基于科研证据的学术演示文稿生成与质量审计** · Draft

把论文、研究数据、文献、实验结果和研究报告，转成科学准确、证据可追溯、可编辑、可复查的 PowerPoint。它按文献汇报、组会、会议、开题、进展、答辩和基金汇报使用不同叙事，而不是只改标题。科研 PPT 不等于商业 PPT：不能为了版式改写事实、统计结果、实验图或结论。

| 项 | 说明 |
| --- | --- |
| 适用 | 需要从科研材料生成可编辑学术演示文稿，并保留证据与 QA 记录 |
| 产出 | PPTX、大纲、演讲者备注、证据台账、QA 报告、source JSON；渲染工具可用时另附预览 |
| 不做 | 编造数据或引用；从图片像素估数；未执行渲染时声称视觉 QA 通过；覆盖用户文件 |
| 衔接 | 可读取其他 Skill 产出的用户文件；没有这些文件时仍可独立工作 |
| 入口 | [`.agents/skills/research-presentation/`](.agents/skills/research-presentation/) |

## Research Presentation

`research-presentation` 的定位是 Evidence-grounded Academic Presentation Generation。

支持的场景：Journal Club、课题组组会、学术会议、开题报告、研究进展、学位论文答辩、科研项目申请汇报。用户未指定场景时，系统会推断默认场景并明确告知。

核心能力：多格式摄取、研究理解、证据台账、Ghost Deck、固定学术布局、可编辑 PPTX、演讲者备注、隐藏备用页、五层 QA、人工修改保护。

输入：PDF、DOCX、Markdown、TXT、XLSX、CSV、PNG、JPG、JPEG、SVG、已有 PPTX。

输出：可编辑 PPTX、幻灯片大纲、备注、证据台账、QA 报告、接触印相或未渲染说明、source JSON，以及可选 PDF 预览。

证据追踪：使用 `SRC-` / `EVD-` / `CLM-` / `SLD-` / `AUD-`。`verified` 只表示已在所给材料中定位，不等于独立科学验证。

自动 QA：L1 内容、L2 科学、L3 结构、L4 版式估计、L5 人工清单。PPTX 生成成功不等于 QA 通过。LibreOffice 不可用时，视觉渲染记为未执行。

安装：先安装该 Skill，再在 Skill 目录执行 `npm install`。生成 PPTX 需要 Node.js 18+ 与 Python 3.10+。

使用示例：

```text
Generate an academic presentation from this research paper.
```

```text
Create a journal club presentation with critical appraisal.
```

```text
Create a research progress presentation using my experimental results.
```

在 Skill 安装目录可运行：

```bash
npm install
python scripts/run_pipeline.py --input examples/medical-research --outdir ./presentation_out --scenario journal-club
```

示例数据均为 synthetic，不是真实实验结果。详见 [`.agents/skills/research-presentation/`](.agents/skills/research-presentation/)。

## 设计原则

ScholarlyOps 把学术可靠性放在语言流畅度之前。

1. **事实保真。** 不为文采改动样本量、数值、单位、设计、统计推断或结论强度。无法确认的信息明确标记，不自行补全。
2. **证据可追溯。** 重要主张尽量关联原文、图表、数据或文献位置。无法核查时，区分为待核实或未经支持。
3. **修改可审计。** 尽可能保留原文、修订、理由、证据和待作者确认项。默认生成新输出。
4. **科学谨慎。** 表达的确定程度必须与证据强度匹配。优化表达，不等于强化结论。
5. **模块化协作。** 各 Skill 职责分开。文献检索不代替写作，写作不代替审计，防御性写作审计也不代替引用核验。
6. **可验证、可改进。** 结构验证、脚本测试、合成案例和真实场景评测分开报告。未执行的检查不记为通过。

成熟度定义见 [产品规格](docs/PRODUCT_SPEC.md)：`Draft` / `Beta` / `Stable`。当前无一 Skill 超过 Draft。

## 安装

最终用户的主路径是：**让当前 Agent 把 Skill 装到用户级全局目录**。不必先克隆本仓库，也不必默认装进业务项目。一句自然语言不能保证所有 Agent 都自动成功，完整路径见 [安装指南](docs/zh-CN/installation.md)。

### 推荐：让 Agent 安装

把下面整段复制到 Cursor / Claude Code / Codex 等当前会话：

```text
请帮我安装 ScholarlyOps Skills。

仓库：https://github.com/dxl11/scholarlyops-skills
权威路径：.agents/skills/

七个 Skills（请先列出并让我选择全部或指定若干）：
1. research-context
2. literature-search
3. evidence-writing
4. manuscript-audit
5. review-response
6. defensive-writing-audit
7. research-presentation

要求：
1. 识别当前 Agent 名称与操作系统（Windows / macOS / Linux）。
2. 优先使用本 Agent 的官方/内置安装方式；若不可用，再使用经核实的全局目录复制或 CLI 备用方案。
3. 安装到用户级全局技能目录，供多个项目复用；不要默认装进当前业务项目目录。
4. 安装前检查目标目录；若同名 Skill 已存在，先说明冲突并征求确认，未经确认不得覆盖。
5. 保留所选 Skill 的完整必要内容：SKILL.md、references/、scripts/、examples/ 等（不要只拷一个空壳）。
6. 安装后报告实际文件路径，并说明如何在本 Agent 中验证是否已加载（例如 / 菜单搜索 Skill 名）。
7. 若无法完成安装，清楚说明原因，并给出本仓库文档中的替代方式（原生插件路径 / CLI）。
8. 不要执行未经审查的远程脚本；不要写入真实 API Key 或凭据；不要改写 Git 历史。
```

### 备用：npx skills

需要 Node.js 18+。备用安装器是 [`npx skills`](https://github.com/vercel-labs/skills)。仓库元数据记录的维护环境验证版本是 1.7.4；当前 `npx` 可能解析到更新的 CLI 版本。

```bash
npx skills add dxl11/scholarlyops-skills --list
npx skills add dxl11/scholarlyops-skills --global --agent cursor claude-code --skill '*'
npx skills add dxl11/scholarlyops-skills --global --agent cursor --skill manuscript-audit
npx skills list --global
```

安装后打开工作项目，用 `/` 搜索或点名 Skill。**文件落盘不等于已经加载。**

相关文档：[完整安装指南](docs/zh-CN/installation.md) · [Cursor 验收](docs/zh-CN/cursor-smoke-test.md) · [Installation (EN)](docs/en/installation.md)

当前不能宣称的安装能力：

- 本仓库尚未提供已验证的 Cursor / Claude 官方 Marketplace 插件包。
- 本地 `npx skills add . --list` 当前可列出 7 个 Skill，其中包括 `research-presentation`。这只说明本地发现成功，不等于远程安装或 IDE 加载已经验证。
- Cursor IDE `/` 加载仍待用户 smoke-test。
- Codex 与 Claude Code 的端到端安装，文档已核对，本环境未实测。

## 使用示例

以下示例都要求使用稿件或材料副本，并保留原始文件。

### 示例一：整理研究材料

适用：[`research-context`](.agents/skills/research-context/)

1. 提供研究笔记、已有结果、限制和已知文献。
2. 要求区分事实、解释、推论、缺失项和待核实项。
3. 检查输出中的 `MISSING` 与证据状态，确认没有被补造的内容。
4. 将整理后的记录交给后续检索或写作任务。

### 示例二：检查论文一致性

适用：[`manuscript-audit`](.agents/skills/manuscript-audit/)

1. 准备论文副本，提供摘要、相关正文、图注 / 表注和可选参考文献。
2. 启用 `manuscript-audit`，要求核对数字、单位、研究结果和结论。
3. 阅读分级报告，逐项核对位置、证据和待确认项。
4. 对脚本无法确认的语义问题做人工复核。

| 等级 | 含义 |
| --- | --- |
| Critical | 可能改变科学解读的已确认冲突 |
| Major | 重要不一致或证据缺口，需优先处理 |
| Minor | 术语或次要表述问题 |
| Needs Review | 语义可疑或证据不足，不能当作已确认错误 |

没有来源支持的猜测，最多标为 Needs Review。无法核查不等于错误；未发现错误也不等于证明不存在错误。

### 示例三：检查防御性写作

适用：[`defensive-writing-audit`](.agents/skills/defensive-writing-audit/)

1. 准备论文、段落或审稿回复副本。
2. 启用该 Skill，先执行 Audit。
3. 阅读候选问题、保护项、修改建议和待确认事项。
4. 如需修改，再执行 Revise，并用 Verify 检查科学含义是否被改动。
5. 保留原文与新输出，不直接覆盖原稿。

无语义模型时，Verify 的总体状态应为 `NOT_VERIFIED`，不能把未执行的模型检查写成通过。

### 示例四：生成学术演示文稿

适用：[`research-presentation`](.agents/skills/research-presentation/)

1. 提供论文、数据表或研究报告副本，并说明场景、时长和语言。
2. 启用该 Skill，先得到证据台账和 Ghost Deck。
3. 生成可编辑 PPTX，并阅读 QA 报告中未执行的检查。
4. 保留原始材料与新输出目录，不覆盖已有文件。

```text
Generate an academic presentation from this research paper.
```

```text
Create a journal club presentation with critical appraisal.
```

```text
Create a research progress presentation using my experimental results.
```

## 项目状态

> 本项目处于开发中。下列信息用于说明当前能力边界，不表示已经正式发布或获得认证。

七个 Skill 均为 **Draft**：工作流、职责边界和本地检查已经建立，但还没有完成大规模真实论文验证，也没有完成真实数据库检索的规模化执行验证。

| Skill | 状态 | 主要待验证事项 |
| --- | --- | --- |
| `research-context` | Draft | 真实科研材料上的整理效果 |
| `literature-search` | Draft | 真实数据库检索执行与结果核对 |
| `evidence-writing` | Draft | 真实学术文本中的证据约束效果 |
| `manuscript-audit` | Draft | 真实论文盲测与语义审计能力 |
| `defensive-writing-audit` | Draft | 真实稿件标注集与语义保护能力 |
| `review-response` | Draft | 真实审稿意见处理效果 |
| `research-presentation` | Draft | 真实论文演示、复杂 PDF 与渲染后视觉 QA |

### 已知限制

- 全部 Skill 仍为 Draft，不能按 Beta / Stable 或商业化成熟能力理解。
- 合成案例不能替代真实场景评测。`tools/run_evals.py` 只自动评分 `manuscript-audit` 的确定性脚本案例；`agent_semantic` 案例会 skip，不记为通过。
- `literature-search` 的仓库级案例全部为语义案例，本地运行器不执行。
- `defensive-writing-audit` 的夹具放在 Skill 目录内，`tools/run_evals.py` 当前不评分该 Skill。
- `research-presentation` 的测试与示例放在 Skill 目录内。LibreOffice 未安装时，不得把渲染或视觉 QA 记为通过。原生 OMML 公式尚未实现。
- 部分脚本只能做确定性或启发式检查，不能独立完成复杂语义判断。
- 程序测试通过，不等于论文审计能力已经充分验证。
- 文献 API、自动投稿等能力尚未实现，只列于 [路线图](docs/ROADMAP.md)。
- **许可证尚未确定。** 根目录目前没有 `LICENSE`。在添加许可证之前，不得宣称 MIT、Apache-2.0 或其他许可证。见 [open-questions.md](docs/decisions/open-questions.md)。
- 品牌名称只做过轻量检索，**不是**商标法律清核。见 [`project.json`](project.json)。
- 安全披露途径见 [SECURITY.md](SECURITY.md)。GitHub 私密漏洞报告是否已启用，需维护者在网页端确认；仓库没有单独编造的安全邮箱。

### 评测如何分层

1. **结构验证**：检查 Skill 文件、目录和有限的元数据字段。
2. **脚本测试**：检查确定性逻辑是否按预期运行。
3. **合成案例评测**：检查预设场景下的行为。
4. **真实场景评测**：使用真实或已脱敏材料，由人工或其他可靠方法评估。
5. **语义能力验证**：确认 Agent 是否正确理解研究上下文、证据关系和科学含义。

这五层不能互相替代。合成集上的通过，不代表真实科研场景中的同等准确率。说明见 [评测说明](evals/README.md)。

## 开发与验证

维护者可克隆仓库后，只编辑 [`.agents/skills/`](.agents/skills/)，不要另维护一套需要手工同步的 Skill 树。

```bash
git clone https://github.com/dxl11/scholarlyops-skills.git
cd scholarlyops-skills
```

环境要求：

- 使用 Skill：兼容的 Agent 环境，优先 Cursor。除 `research-presentation` 外，Skill 本身没有额外的强制业务运行时。
- 运行仓库验证与本地评测：Python **3.10+**，仅标准库。
- `research-presentation` 生成 PPTX 另需 Node.js 18+，并在该 Skill 目录执行 `npm install`。
- 可选：Node.js 18+，用于 `npx skills` 发现与安装验证。

```bash
python tools/validate_skills.py
python -m unittest discover -s tests -v
python -m unittest discover -s .agents/skills/manuscript-audit/tests -v
python -m unittest discover -s .agents/skills/defensive-writing-audit/tests -v
python -m unittest discover -s .agents/skills/research-presentation/tests -v
python tools/run_evals.py
npx skills add . --list
```

`defensive-writing-audit` 的 Skill 内夹具可单独运行：

```bash
python .agents/skills/defensive-writing-audit/scripts/run_case_eval.py
```

测试通过只代表对应测试范围内的结果符合预期。

### 目录结构

```text
scholarlyops-skills/
├── README.md / README_EN.md
├── project.json
├── assets/                      # Logo 与 README 示意图
├── .agents/skills/              # 权威 Skill 源
│   ├── research-context/
│   ├── literature-search/
│   ├── evidence-writing/
│   ├── manuscript-audit/
│   ├── defensive-writing-audit/
│   ├── review-response/
│   └── research-presentation/
├── docs/                        # 产品、架构、安装、决策
├── evals/                       # 合成评测案例
├── tools/                       # validate_skills.py / run_evals.py
├── tests/
└── .github/workflows/
```

## 学术诚信与数据安全

- 不得伪造实验、数值、引文支持或“已完成修改”。
- 不得将未经核实的信息标记为已验证。
- 不得为了改善表达而改变研究事实或结论强度。
- 默认不覆盖用户原始稿件。
- 证据状态使用：`verified` / `partially_supported` / `unverified` / `unsupported` / `conflicting`。模型“觉得合理”不等于 `verified`。
- 引用核验分层进行：文献是否存在 → 元数据是否正确 → 内容是否支持主张 → 引用是否适合当前论证。一条真实存在的文献，不代表它支持当前句子。
- 私有稿件与输出目录由 [`.gitignore`](.gitignore) 保护，包括 `manuscripts/private/`、`papers/private/`、`outputs/` 等路径。
- 涉及真实研究材料时，应遵守所在机构、期刊和数据提供方的保密要求。
- 安全问题按 [SECURITY.md](SECURITY.md) 私下报告，不要在公开 Issue 中粘贴密钥或未脱敏稿件。

## 贡献与文档

欢迎改进文档、评测案例、验证工具和 Skill 指令。贡献前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。中英文 README、安装说明和架构文档应保持核心事实一致；不要虚构已完成功能、测试成绩或许可证。

- [产品规格](docs/PRODUCT_SPEC.md)
- [路线图](docs/ROADMAP.md)
- [架构（中文）](docs/zh-CN/architecture.md) · [Architecture (EN)](docs/en/architecture.md)
- [待决策事项](docs/decisions/open-questions.md) · [插件分发说明](docs/decisions/plugin-distribution.md)
- [评测说明](evals/README.md) · [更新日志](CHANGELOG.md)
- [English README](README_EN.md)

<div align="center">

ScholarlyOps 希望帮助研究者减少重复劳动，把精力留给提出问题、理解证据、形成判断，并对自己的研究负责。

[官方网站](https://ailwb.com/) · [GitHub](https://github.com/dxl11/scholarlyops-skills)

<sub>ScholarlyOps · Evidence-Centered Academic Research Workflows</sub>

</div>
