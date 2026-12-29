# 证据台账 · research-presentation

## ID

- `SRC-xxx` 来源文件
- `EVD-xxx` 证据条目
- `CLM-xxx` 主张
- `SLD-xxx` 幻灯片
- `AUD-xxx` 审计问题

## 必须记录的字段

原文主张、数值、单位、统计结果、置信区间、P 值、效应量、表格、原始图、参考文献线索、来源文件、页码或字符定位、表号、图号。

## 状态

`verified` / `partially_supported` / `unverified` / `unsupported` / `conflicting`

本 Skill 脚本把“在所给来源中定位到该字符串”记为 `verified` + `verification_scope: source_presence`。这只说明材料里出现过，**不等于**独立复核实验或统计。

## 图的来源类型

- `original_figure`：从论文或用户文件提取的原图
- `reconstructed_figure`：用原始数据按统计定义重绘
- `newly_generated_figure`：用表格或 CSV 数值新生成的图
- `image_derived`：只有图片、没有原始数据。禁止假装得到精确读数

## 主张纪律

- 作者讨论中的解释保持为解释
- 相关不得改写成因果
- 找不到来源的数字不得上主幻灯片
