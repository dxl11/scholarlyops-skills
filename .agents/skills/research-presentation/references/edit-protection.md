# 人工修改保护 · research-presentation

用户会在 PowerPoint 里手改生成稿。第一版策略：

1. 保留原始生成版本及其 SHA-256。
2. 若用户文件哈希不同，判定可能存在手工修改。
3. 复制并保留用户文件。
4. 新内容写入新版本目录，不覆盖原文件或用户文件。
5. 输出冲突报告，说明第一版不自动合并手工改动。

命令：

```bash
python scripts/protect_edits.py --original generated.pptx --user-file edited.pptx --out-dir protection_out
```
