# RAG 与 WebSearch 使用说明

当前项目采用“约束优先 RAG”，不是传统的“召回相似方案后让大模型照着写”。

设计原则：

- 知识库只提供规范、约束、公式、接口、验证方法和证据来源。
- Agent 必须基于当前任务输入和工程工具重新推导方案。
- 设计报告或历史案例只能作为背景参考，不允许直接复制架构、参数或部件布局。
- 联网搜索只用于补充最新信息，不能覆盖本地规范和工程计算结果。

## 1. 放入资料

新增资料放入：

```text
F:\cubeset\cubesat_mvp\doc\raw
```

支持：

- `.pdf`
- `.docx`
- `.docm`
- `.txt`
- `.md`

## 2. 重建本地知识库

按顺序运行：

```powershell
cd F:\cubeset\cubesat_mvp
F:\conda\envs\cubesat_env\python.exe rag\extract_docs.py
F:\conda\envs\cubesat_env\python.exe rag\build_index.py
F:\conda\envs\cubesat_env\python.exe rag\build_constraint_index.py
```

这三步不调用大模型，不消耗 token。

主要产物：

```text
doc/extracted/metadata.json
doc/chunks/chunks.jsonl
doc/indexes/keyword_index.json
doc/indexes/constraint_cards.jsonl
doc/references.md
```

## 3. 建立向量索引

```powershell
F:\conda\envs\cubesat_env\python.exe rag\embed_index.py
```

这一步会调用云端 embedding API，并消耗对应额度。

输出：

```text
doc/indexes/vector_index.json
```

`embed_index.py` 支持断点续跑和每批保存。如果网络中断，重新运行同一命令即可继续补齐未完成的 chunk。

如果暂时不运行 embedding，系统仍可使用关键词索引和约束卡片索引。

如需强制禁用云端向量查询，只使用本地约束卡片和关键词索引：

```powershell
$env:RAG_DISABLE_VECTOR="1"
$env:RAG_DISABLE_WEB="1"
F:\conda\envs\cubesat_env\python.exe rag\hybrid_retriever.py "6U lunar cubesat power thermal pointing constraints"
```

## 4. 检索测试

```powershell
F:\conda\envs\cubesat_env\python.exe rag\hybrid_retriever.py "6U lunar cubesat power thermal pointing constraints"
```

返回结果分两层：

- `constraint_results`：约束卡片，优先给 Agent 用于设计和验证。
- `local_results`：原文证据段落，用于追溯来源。

## 5. WebSearch

WebSearch 用于补充最新信息。配置位置：

```text
configs/model_api.yaml
configs/rag.yaml
.env
```

密钥读取优先级：

```text
DASHSCOPE_API_KEY -> MONI_API_KEY -> SEARCH_API_KEY
```

WebSearch 结果只作为外部上下文，必须与本地规范、工程计算和验证规则交叉检查。
