# 语义分析接口 · defensive-writing-audit

本仓库没有内置 LLM HTTP 客户端，也不虚构模型 API。上下文判断默认由本地启发式分析器完成。若宿主 Agent 或其他模型调用方能够提供语义判断，可通过同一接口接入。

## 分层

1. 确定性规则检测
2. 保护规则过滤
3. 上下文语义判断
4. 风险评分
5. 修改建议（只建议，不覆盖原文）

## 分析器约定

分析器需提供：

- `available() -> bool`
- `analyze(payload: dict) -> dict`

`payload` 至少包含：

- `finding`：当前候选
- `sentence` / `prev_sentence` / `next_sentence`
- `paragraph_text` / `paragraph_role`
- `protection_hits`
- `document_limited`：是否只有局部文本

`analyze` 返回：

- `necessary`：是否具有必要学术功能
- `can_state_directly`：是否可直接表达
- `repeated`：是否与邻近内容重复
- `functions.limitation/statistical/methodological/evidence_qualification/scope`
- `academic_function`
- `recommendation`：`retain` / `delete_frame` / `simplify` / `merge` / `review`
- `suggested_text`：建议文本，可为空
- `confidence`
- `explanation`
- `source`：`heuristic` / `callable` / `unavailable`

## 降级

- 未提供模型分析器时，使用 `HeuristicSemanticAnalyzer`
- 分析器不可用或调用失败时，回退到启发式结果
- 报告必须写明：模型语义判断未执行，或已执行
- 启发式结果仍是辅助判断，不是最终学术结论

## 接入示例

宿主可实现与 `CallableSemanticAnalyzer` 兼容的可调用对象。本 Skill 不负责发起外部网络请求。
