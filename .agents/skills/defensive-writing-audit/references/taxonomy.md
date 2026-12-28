# 分类体系 · defensive-writing-audit

后续规则库、检测报告、测试集和 Prompt 统一使用下列编号。

| ID | 名称 | 中文名 |
|----|------|--------|
| D01 | Unnecessary Disclaimers | 不必要的免责声明 |
| D02 | Excessive Uncertainty | 过度不确定性 |
| D03 | Pre-emptive Justification | 预防性辩解 |
| D04 | Self-Undermining Language | 自我削弱表达 |
| D05 | Repeated Limitation Statements | 重复强调研究局限 |
| D06 | Over-Explaining Scope | 过度解释研究范围 |
| D07 | Excessive Concessions and Hedging | 过度让步与缓和 |
| D08 | Responsibility Avoidance | 模糊责任与回避表达 |
| D09 | Contribution Dilution | 研究贡献削弱 |

组合规则：C01–C10。

保护类别：研究设计、统计学、证据强度、研究局限、范围限定、引用和来源。

单独出现的 `may`、`might`、`could`、`suggest`、`however`、`although`、`preliminary`、`limited` 等词不能作为删除依据。必须结合句子和段落判断。

D07 与 D09 默认只提出修改建议，不得仅凭分类结果自动修改。C02 只在多个缓和词修饰同一命题时成立，不得仅按情态词数量判断。

每个分类均包含定义、中英文表达、正反例、语境条件、保护条件、建议动作和严重度指引。机器可读定义见 [rules/taxonomy.json](rules/taxonomy.json)。格式校验见 [../scripts/validate_rules.py](../scripts/validate_rules.py)。
