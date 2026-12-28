---
name: defensive-writing-audit
description: >-
  Detect, score, and optionally revise unnecessary defensive writing in scholarly
  manuscripts while preserving scientific caution, evidence strength, limitations,
  and citations. Use when the user asks for defensive writing audit, hedging review,
  disclaimer cleanup, contribution-statement tightening, or reviewer-response tone
  review. Never overwrite the original manuscript, never treat cautious academic
  language as automatically defective, and never equate defensive writing with
  AI-generated text.
---

# defensive-writing-audit · 防御性写作审计

**成熟度**：Draft（规格、规则库、分层检测、保守修改、启发式语义验证与合成测试集已建立；真实稿件验证待完成）  
**品牌**：ScholarlyOps（本 Skill 可独立安装；不依赖仓库其他文件）  
**输出默认**：新报告或新文本，例如 `defensive_writing_audit_report.md`；默认不覆盖原稿

## 何时使用

用户提供论文、段落或审稿回复，需要识别**没有必要的防御性表达**，并判断这些表达能否在不改变科学含义的情况下删除、合并或改写时。

## 不负责

- 检查引用是否真实
- 验证实验数据或统计计算
- 判断研究结论是否有充分证据
- 全面审查论文逻辑
- 判断文本是否由 AI 生成
- 把 `may` / `might` / `could` / `suggest` 等单词直接当作删除依据

上述工作交给对应 Skill 或作者判断：证据支持看 `evidence-writing`，跨章节一致性看 `manuscript-audit`，审稿意见追踪看 `review-response`。

## 核心原则

1. 科学谨慎不等于防御性写作。
2. 优化目标是减少无信息增量的防御措辞，同时保持原有证据强度。
3. 必须保留统计学限定、研究设计限定、样本与时间范围、因果边界、文献证据边界、不确定性与真实研究局限。
4. 先识别，再判断，再修改；禁止只凭关键词删除。
5. 拿不准时保留原文，并标记人工复核。

## 输入

- 学术文本：全文、指定章节或段落
- 可选：章节名称、学科、目标期刊语气
- 工作模式：`Audit` / `Revise` / `Verify` / `Reviewer Response`
- 审稿回复模式需要用户提供回复草稿

材料不足或只有局部段落时，继续分析已提供文本，并声明全文重复检查的局限。不得擅自推断未提供的章节结构。

## 工作流程

1. 阅读 [references/prompts/system-prompt.md](references/prompts/system-prompt.md) 与 [references/integrity.md](references/integrity.md)。
2. 按用户目标选择模式 Prompt：
   - Audit：[references/prompts/audit-prompt.md](references/prompts/audit-prompt.md)
   - Revise：[references/prompts/revise-prompt.md](references/prompts/revise-prompt.md)
   - Verify：[references/prompts/verify-prompt.md](references/prompts/verify-prompt.md)
   - Reviewer Response：[references/prompts/reviewer-response-prompt.md](references/prompts/reviewer-response-prompt.md)
3. 使用统一分类 D01–D09，见 [references/taxonomy.md](references/taxonomy.md) 与 [references/rules/taxonomy.json](references/rules/taxonomy.json)。
4. 词库、组合规则、保护规则与评分规则分别见：
   - [references/rules/english-lexicon.json](references/rules/english-lexicon.json)
   - [references/rules/chinese-lexicon.json](references/rules/chinese-lexicon.json)
   - [references/rules/combination-rules.json](references/rules/combination-rules.json)
   - [references/rules/protection-rules.json](references/rules/protection-rules.json)
   - [references/rules/scoring-rules.json](references/rules/scoring-rules.json)
   - [references/rules/context-cues.json](references/rules/context-cues.json)
5. 按“候选命中 → 保护过滤 → 上下文判断 → 评分 → 建议”处理。关键词命中只产生候选，不直接等于应修改。上下文层默认使用本地启发式；语义接口见 [references/semantic-interface.md](references/semantic-interface.md)。
6. Audit 只检测不改写；Revise 只改有明确依据的表达；Verify 检查科学含义是否保持。
7. 输出遵循 [references/schemas/finding.schema.json](references/schemas/finding.schema.json)、[references/schemas/report.schema.json](references/schemas/report.schema.json) 与 [references/report-template.md](references/report-template.md)。

规则格式可用 `python scripts/validate_rules.py` 检查。分层候选检测：

```bash
python scripts/detect_defensive_writing.py --input <file> --json
```

该引擎输出候选、保护标记、启发式上下文判断、风险分数和修改建议，不改写原文。默认不调用模型；模型不可用时回退到规则级结果，并在报告中声明局限。可用 `--semantic-mode off` 关闭上下文层。脚本不可用时，仍可按本文件与 Prompt 做人工/Agent 审计，并声明“程序检测未执行”。

Audit / Revise / Verify：

```bash
python scripts/run_workflow.py --mode Audit --input <file>
python scripts/run_workflow.py --mode Revise --input <file> --output defensive_writing_revised.md
python scripts/run_workflow.py --mode Verify --input <file> --revised defensive_writing_revised.md
python scripts/run_workflow.py --mode "Reviewer Response" --input <file>
```

默认标准输出仍是 JSON。需要 Markdown 时可加 `--format markdown` 或 `--markdown <file>`。Markdown 由脚本生成，不替代 JSON 契约。

Revise 只自动应用有明确依据、置信度足够且通过规则级保真检查的 `delete_frame` 与保守 `simplify`。D07 / D09 只给建议，不因分类结果自动修改。保护项、低置信度项和验证失败项保持原文。输出必须写到新文件，禁止覆盖原稿。Verify 目前是规则级检查；模型语义验证未执行时，整体状态为 `NOT_VERIFIED`，不得记为语义等价通过。

## 输出契约

报告至少包含：总体风险、检测数量、分类分布、高/中/低风险项、建议保留项、建议修改项、修改前后对比、修改理由、语义保护检查。

每条 finding 至少包含：`id`、`category`、`severity`、`score`、`original_text`、`matched_expression`、`context`、`explanation`、`academic_function`、`protection_status`、`recommendation`、`revised_text`、`confidence`。

风险分数是写作审查辅助指标，不是论文质量、学术诚信或 AI 生成概率。

## 异常处理

| 情况 | 行为 |
|------|------|
| 只有局部段落 | 分析给定文本；声明无法做可靠的全文重复检查 |
| 表达可能是必要科学限定 | 标记 Protected 或建议保留 |
| 修改可能改变证据强度、因果或统计含义 | 不自动应用；要求人工确认 |
| 用户要求覆盖原稿 | 拒绝覆盖；提供新文件或对照报告 |
| 用户要求判断是否 AI 生成 | 拒绝；说明本模块不做 AI 检测 |
| 低置信度判断 | 保留原文并列入待确认项 |

## 与其他 Skill

均可独立运行。可选衔接：写作后检查防御措辞；审计前后保持证据强度；审稿回复追踪仍由 `review-response` 负责，本模块只处理回复中的过度防御语气。

## 参考

- [README.md](README.md)
- [references/usage.md](references/usage.md)
- [references/methodology.md](references/methodology.md)
- [references/limitations.md](references/limitations.md)
- [references/changelog.md](references/changelog.md)
- [examples/audit_report_snippet.md](examples/audit_report_snippet.md)
- [scripts/validate_rules.py](scripts/validate_rules.py)
- [scripts/detect_defensive_writing.py](scripts/detect_defensive_writing.py)
- [scripts/semantic_analyzer.py](scripts/semantic_analyzer.py)
- [scripts/revise_text.py](scripts/revise_text.py)
- [scripts/verify_meaning.py](scripts/verify_meaning.py)
- [scripts/run_workflow.py](scripts/run_workflow.py)
- [scripts/run_case_eval.py](scripts/run_case_eval.py)
- [scripts/score_annotations.py](scripts/score_annotations.py)
- [tests/fixtures/cases.json](tests/fixtures/cases.json)
- [references/semantic-interface.md](references/semantic-interface.md)
- [references/annotation-protocol.md](references/annotation-protocol.md)

## 限制

- Draft：分层检测、保守修改、启发式语义验证与合成测试集已交付。
- 规则命中是候选，不是最终学术判断。
- 当前没有真实稿件人工标注集；合成夹具上的 Precision / Recall / F1 不得宣传为真实场景准确率。
- 独立安装时仅依赖本目录文件。
