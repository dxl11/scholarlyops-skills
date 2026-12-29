# 已知限制 · research-presentation

- 成熟度为 Draft。
- PDF 解析使用标准库内容流，不是完整商业级 PDF 引擎。
- 扫描 PDF 的 OCR 依赖本机 Tesseract；未安装则报告 `ocr_unavailable`。
- 原生 OMML 公式未实现；公式以可编辑文本写入，并在构建报告中声明 `native_omml: false`。
- 视觉 QA 依赖 LibreOffice 实际渲染；未执行不得标为通过。
- 第一版不自动合并用户手工修改。
- 箱线图、森林图、Kaplan-Meier、热图需要来源中的数值摘要；只有图片时保留原图并标记 `image_derived`。
- `pptxgenjs` 的传递依赖 `image-size` 存在已知审计公告；本 Skill 默认只嵌入 PNG/JPEG，仍应关注上游修复。
- 合成测试数据不是真实实验结果。
