# Changelog · defensive-writing-audit

本文件只记录本 Skill 的变更。仓库级变更见仓库根目录 `CHANGELOG.md`。

## [Unreleased]

### Added

- 建立 Draft 模块规格：`SKILL.md`、README、完整性摘要、使用说明、方法说明、限制说明。
- 保存系统 Prompt 与四种工作模式 Prompt。
- 建立 D01–D09 分类、中英文词库、C01–C10 组合规则、保护规则与评分规则的基线文件。
- 建立 Finding / Report 输出 Schema 与报告模板。
- 建立测试目录说明。
- 补全 D01–D09 的正反例、语境条件、保护条件、建议动作与严重度指引。
- 中英文词库改为独立条目，并为每条候选表达补充语境判断。
- 补全 C01–C10 与六类保护词库的中英文条目。
- 新增 `scripts/validate_rules.py` 与 `tests/test_rules.py`。
- 新增确定性检测引擎 `scripts/detect_defensive_writing.py` 与 `tests/test_detect.py`。
- 新增上下文线索、语义分析接口、启发式分析器与降级路径。
- 检测引擎改为分层流水线，输出建议文本但不改写原文。
- 新增 `scripts/revise_text.py`、`scripts/verify_meaning.py` 与 `scripts/run_workflow.py`。
- 新增 Audit / Revise / Verify 工作流测试 `tests/test_revise_verify.py`。
- 读取文本时兼容 UTF-8 BOM，避免 Windows 稿件修订后出现大小写或残留空白问题。
- 新增合成案例集 `tests/fixtures/cases.json`、评测脚本 `scripts/run_case_eval.py` 与 `tests/test_cases.py`。

### Changed

- V1.1：D07/D09 改为只建议、不自动修改；分类示例不再抬高证据强度。
- V1.1：C02 改为按命题范围判断叠加缓和，并列命题中的独立情态词不再仅因计数触发。
- V1.1：保护词库增加常见局限表达及句法变体；保护命中不是绝对正确。
- V1.1：Verify 区分 `PASS` / `PASS_WITH_WARNINGS` / `FAIL` / `NOT_VERIFIED`；无模型时 `semantic_model_check = NOT_EXECUTED`，整体不得标为语义等价 PASS。
- V1.1：CLI 增加 `Reviewer Response` 与可选 Markdown 报告；默认 JSON 契约保持不变。
- V1.1：补充中文 D03/D06/D07 等案例，以及人工标注规范；当前真实标注样本数为 0。

### Notes

- 成熟度保持 Draft。
- 检测引擎、规则库与合成测试集已经交付。
- 语义模型尚未接入。
- 合成夹具指标只描述当前封闭测试集，不代表真实稿件准确率。
- 真实人工标注指标尚未计算。
