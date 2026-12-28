# 人工标注规范 · defensive-writing-audit

本规范用于真实稿件人工标注。当前仓库**没有**真实标注样本，不得据此虚构 Precision / Recall / F1。

合成夹具指标与真实人工标注指标必须分开统计，禁止混合。

## 样本字段

每条标注至少包含：

- `sample_id`
- `language`
- `manuscript_section`
- `original_text`
- `sentence_id`
- `paragraph_id`
- `category`
- `defensive_status`
- `academic_function`
- `protection_status`
- `recommended_action`
- `reviewer_notes`
- `annotator_id`

机器可读结构见 [schemas/annotation.schema.json](schemas/annotation.schema.json)。

## 标签

| 标签 | 含义 |
|------|------|
| `DEFENSIVE` | 明确存在不必要的防御性表达 |
| `NON_DEFENSIVE` | 合理学术谨慎、正常限定或直接表达 |
| `PROTECTED` | 具有必须保留的科学功能 |
| `UNCERTAIN` | 需要进一步人工判断 |

## 双人独立标注与仲裁

1. 两名标注者独立阅读同一脱敏样本，互不可见对方标签。
2. 分别记录 `annotator_id`、标签、类别与建议动作。
3. 若 `defensive_status` 或 `recommended_action` 不一致，进入仲裁。
4. 仲裁者不得使用合成夹具分数替代人工判断。
5. 未完成仲裁的样本保持 `UNCERTAIN`，不得计入最终真实指标。

## 统计口径

在真实标注集上分别报告：

- Overall Precision / Recall / F1
- D01–D09 分类 Precision / Recall / F1
- Protected Expression False Positive Rate
- Harmful Revision Rate

没有真实标注数据时，上述指标一律记为未计算。

## 数据许可

不得把未经许可的真实论文全文放入仓库。真实样本须脱敏，并确认使用权后再入库。
