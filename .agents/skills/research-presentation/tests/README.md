# tests · research-presentation

这些测试使用合成夹具，不代表真实论文效果。

```bash
npm install
python -m unittest discover -s tests -v
```

覆盖：frontmatter、Schema、PDF/图片/表格解析、数值追溯、证据映射、PPTX 结构、备注、隐藏页、溢出估计、图表规划、中文/英文/混排、拒绝覆盖。

LibreOffice 渲染与 Tesseract OCR 仅在本机工具存在时才会实际执行；缺席时相关状态必须是未执行或 `ocr_unavailable`，测试不得把它们记为视觉通过。
