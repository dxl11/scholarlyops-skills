# 工作流细则 · research-presentation

Agent 应按 SKILL.md 的八个阶段执行，并优先调用本目录脚本，而不是手写自由坐标的 PPTX 脚本。

推荐命令：

```bash
npm install
python scripts/extract_sources.py --input paper.md data.csv --out source.json
python scripts/extract_evidence.py --ingest source.json --out evidence_ledger.json
python scripts/plan_presentation.py --ingest source.json --evidence evidence_ledger.json --out presentation.json --language en
python scripts/validate_schema.py --schema schemas/presentation.schema.json --input presentation.json
node scripts/build_presentation.js --input presentation.json --output presentation.pptx
python scripts/audit_content.py --presentation presentation.json
python scripts/audit_evidence.py --presentation presentation.json --evidence evidence_ledger.json
python scripts/audit_layout.py --presentation presentation.json --pptx presentation.pptx
python scripts/render_presentation.py --pptx presentation.pptx --out-dir render
```

或一次运行：

```bash
python scripts/run_pipeline.py --input ./materials --outdir ./presentation_out --request-text "journal club"
```

Ghost Deck 必须先通过 `structural_check`。用户要求直接生成时，可以不等人确认大纲，但不能跳过该检查。

布局坐标由 `scripts/pptx/layouts.js` 与 `assets/layouts.json` 决定。Agent 可以改 JSON 中的标题、要点、图表数据和证据 ID，但不应为每页手写 x/y。
