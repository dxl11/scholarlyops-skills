# 使用说明 · defensive-writing-audit

## 工作流 A：只检测

1. 提供学术文本。
2. 执行 Audit。可运行 `python scripts/run_workflow.py --mode Audit --input <file>`。
3. 阅读检测报告中的候选、保护项、上下文判断和建议文本。
4. 不修改原文。建议文本尚未应用；`revision_summary.applied` 必须为 false。

## 工作流 B：检测并优化

1. 执行 Audit。
2. 优先处理高风险和中风险项。
3. 执行 Revise：`python scripts/run_workflow.py --mode Revise --input <file> --output defensive_writing_revised.md`。
4. 执行 Verify：`python scripts/run_workflow.py --mode Verify --input <file> --revised defensive_writing_revised.md`。
5. 低置信度或可能改原意的修改留给作者确认。修订结果必须写入新文件。

## 工作流 C：只检查特定段落

用户可只提供 Introduction、Discussion、Conclusion 或其他段落。系统只分析指定文本。若没有全文，必须声明全文重复性检查受限。

## 工作流 D：审查 Reviewer Response

输入审稿回复。识别不必要道歉、重复承认、过度辩解和含糊修改说明。保留礼貌、合理解释、必要学术立场，以及已经实际完成的修改描述。

CLI：

```bash
python scripts/run_workflow.py --mode "Reviewer Response" --input <file>
```

该模式目前只做检测，不自动改写回复。深度改写仍按 [prompts/reviewer-response-prompt.md](prompts/reviewer-response-prompt.md) 由 Agent 执行。

## 输出文件建议名

- `defensive_writing_audit_report.md`
- `defensive_writing_revised.md`
- `defensive_writing_verify_report.md`

默认标准输出为 JSON。可用 `--format markdown` 或 `--markdown defensive_writing_audit_report.md` 生成 Markdown 报告。默认不覆盖原稿。
