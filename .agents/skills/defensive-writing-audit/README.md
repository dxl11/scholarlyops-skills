# defensive-writing-audit

ScholarlyOps 独立 Skill：在不改变科学含义的前提下，识别并减少学术文本中不必要的防御性表达。

英文定位：Evidence-Calibrated Academic Defensive Writing Detection and Revision System。

## 它做什么

- 检测不必要免责声明、过度不确定性、预防性辩解、自我削弱、重复局限、过度解释范围、过度让步、责任回避和贡献削弱
- 区分必要科学谨慎与无信息增量的防御措辞
- 给出风险分数、修改建议和语义保护检查

## 它不做什么

- 不把 `may`、`might`、`could`、`suggest` 直接当禁用词
- 不把相关改成因果，不把有限证据改成确定性结论
- 不删除真实研究局限、统计限定或必要引用
- 不判断论文是否由 AI 生成
- 不覆盖用户原稿

## 快速使用

1. 安装本目录为独立 Skill。
2. 提供论文、段落或审稿回复。
3. 指定模式：`Audit`、`Revise`、`Verify` 或 `Reviewer Response`。
4. 阅读报告中的保留项、修改项和待确认项。

详细流程见 [references/usage.md](references/usage.md)。Agent 执行入口是 [SKILL.md](SKILL.md)。

## 成熟度

**Draft**。已交付规格、详细规则库、Prompt、输出契约、规则格式校验、分层检测引擎、启发式上下文判断、Audit / Revise / Verify / Reviewer Response CLI，以及合成测试集。语义模型尚未接入。D07 / D09 只给修改建议。Verify 在无模型时整体为 `NOT_VERIFIED`。自动修改只处理有明确依据且通过规则级保真检查的表达，并始终写入新文件。合成夹具指标不得宣传为真实稿件准确率。当前没有真实人工标注结果。风险分数与启发式 confidence 都不是校准概率，也不是论文质量或 AI 生成概率。
