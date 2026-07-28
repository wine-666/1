# 知识库准入与安全迁移

## 1. 当前状态

项目已经支持显式文档清单、生产资料目录和案例隔离目录。现有文件暂时保留在 `doc/raw`，当前 `doc/indexes` 也不自动重建或覆盖。

显式清单位于：

```text
doc/document_manifest.yaml
```

清单不存在或为空时，抽取脚本会进入旧版兼容模式；清单存在时，只有清单中登记的文件会参与抽取。默认只选择 `production_allowed: true` 的记录。

抽取元数据会保存独立的 `chunk_id_prefix`。默认使用原文件 stem，因此以后将文件移动到新目录或采用新的文档 `id` 时，已有 chunk ID、约束卡 ID 和设计变量 `evidence_ids` 不会仅因路径迁移而变化。如需重命名原文件，可在清单中显式保留旧前缀：

```yaml
chunk_id_prefix: old_file_stem
```

## 2. 准入规则

生产资料必须满足：

- 在清单中具有唯一 `id` 和文件路径。
- `production_allowed: true`。
- 使用受支持的 `use_policy`。
- `case_copy_risk: false`。
- 原始文件存在且位于清单所在的 `doc/` 目录树中。

以下组合会被拒绝：

```yaml
production_allowed: true
case_copy_risk: true
```

```yaml
production_allowed: true
use_policy: evaluation_only
```

## 3. 推荐目录

```text
doc/
  production_raw/       # 允许进入生产设计上下文的资料
  case_quarantine/      # 完整型号和案例资料
  document_manifest.yaml
```

只移动或复制文件不会获得索引准入资格，必须同步登记清单。

## 4. 安全构建流程

在正式迁移前，始终先构建独立 staging 产物：

```powershell
F:\conda\envs\cubesat_env\python.exe rag\extract_docs.py `
  --output-dir doc\staging\extracted `
  --references-output doc\staging\references.md

F:\conda\envs\cubesat_env\python.exe rag\build_index.py `
  --extracted-dir doc\staging\extracted `
  --chunks-output doc\staging\chunks\chunks.jsonl `
  --index-output doc\staging\indexes\keyword_index.json

F:\conda\envs\cubesat_env\python.exe rag\build_constraint_index.py `
  --chunks-input doc\staging\chunks\chunks.jsonl `
  --output doc\staging\indexes\constraint_cards.jsonl

F:\conda\envs\cubesat_env\python.exe rag\embed_index.py `
  --chunks-input doc\staging\chunks\chunks.jsonl `
  --output doc\staging\indexes\vector_index.json
```

向量构建会消耗 embedding API 额度。可先运行相同命令并增加 `--dry-run`，检查输入和输出路径。

## 5. 审查后提升

staging 索引至少完成以下检查后才能替换生产索引：

- 文档数量与清单中的生产准入数量一致。
- chunks 中不存在 `production_allowed: false`。
- chunks 中不存在未登记的残留抽取文本。
- 约束卡抽样没有大量目录、页眉或残句。
- 关键词和向量检索不返回隔离案例。
- 向量记录数、唯一 ID 和维度一致。
- 现有设计变量使用的 `evidence_ids` 在新约束卡中仍然存在。
- 完整离线工作流和闭环测试通过。

生产提升目前保留为人工操作，不由脚本自动覆盖 `doc/indexes`。完成审查后，再备份现有索引并将 staging 文件替换到正式位置。

## 6. 当前兼容差异

当前正式 chunks 有 6791 条。按现有 9 份清单资料和旧抽取文本进行兼容 dry-run 时得到 6750 条。差额来自旧抽取目录中的未登记残留文本。

这不会立即改变现有索引。未来使用清单重建 staging 索引时，未登记残留文件会被自动排除。
