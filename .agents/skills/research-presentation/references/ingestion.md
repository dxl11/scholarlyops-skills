# 材料摄取 · research-presentation

每种类型都有明确策略。解析失败必须写入 `status: failed` 或 `ocr_unavailable`，不得返回伪造正文。

| 类型 | 策略 | 失败时 |
|------|------|--------|
| PDF | 标准库解析内容流文本；提取嵌入 JPEG/PNG；按文本与图像分为 native / scanned / mixed | 无文本且无图像 → `failed`；扫描件且无 Tesseract → `ocr_unavailable` |
| DOCX | 读取 `word/document.xml` 段落与表格；导出 `word/media/` 原图 | 缺 document.xml 或 ZIP 损坏 → 异常/`failed` |
| Markdown / TXT | UTF-8 读取；识别管道表格 | 编码失败或空文件 → `failed` |
| XLSX | 读取共享字符串与工作表单元格 | 无工作表 → 异常 |
| CSV | UTF-8 CSV 表 | 无行 → `failed` |
| PNG / JPG / JPEG / SVG | 登记原图与可得尺寸；**不从像素估数** | 文件头无法识别 → `failed` |
| 已有 PPTX | 提取幻灯片与备注文本，供修订或对照 | 无幻灯片 → 异常 |

## PDF 限制

标准库解析器不是完整 PDF 排版引擎。双栏阅读顺序、CID 字体、矢量图可能不完整。此时标记 `partial`，并要求 Agent 对照原文，而不是补写缺失内容。

## OCR 回退

仅当 PDF 被判为扫描件或无可提取文本时尝试 OCR。Tesseract 不存在则停止并报告，不把空白文本当成“论文没有结果”。
