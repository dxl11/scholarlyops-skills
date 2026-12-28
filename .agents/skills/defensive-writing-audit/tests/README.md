# tests · defensive-writing-audit

本目录用于本 Skill 的单元测试与确定性回归。

当前已提供规则库格式校验测试 `test_rules.py`、分层检测测试 `test_detect.py`、上下文判断测试 `test_context.py`、修改验证测试 `test_revise_verify.py`、合成案例测试 `test_cases.py`，以及 V1.1 加固测试 `test_v11_hardening.py`。真实人工标注目录见 `tests/annotation/`；当前样本数为 0。

案例文件：`tests/fixtures/cases.json`

覆盖套件：

- Positive
- Negative
- Mixed
- Regression
- Bilingual
- Semantic Preservation

每条案例包含：

- `test_id`
- `input`
- `expected_categories`
- `expected_action`
- `protected_elements`
- `expected_risk`
- `explanation`

本地测试命令：

```bash
python scripts/validate_rules.py
python scripts/detect_defensive_writing.py --input <file>
python scripts/run_workflow.py --mode Audit --input <file>
python scripts/run_case_eval.py
python scripts/score_annotations.py
python -m unittest discover -s tests -v
```

请在本 Skill 安装目录下运行。未执行的测试不得记为通过。`run_case_eval.py` 输出的 Precision / Recall / F1 只描述当前封闭合成夹具，不得宣传为真实学术场景准确率。
