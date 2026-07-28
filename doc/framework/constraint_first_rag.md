# 约束优先 RAG 设计

本项目不把知识库当作“卫星方案复制库”，而是把它作为智能设计闭环中的规范、约束、公式、接口和验证证据来源。

## 为什么不用传统 RAG 直接生成方案

传统 RAG 通常把相似段落拼接给大模型。对于航天器设计，这会带来两个问题：

- 容易照抄已有卫星任务、构型和参数，导致方案缺乏针对当前任务的推导。
- 设计报告、案例材料中的参数可能只适用于特定任务，直接复用会造成质量、功率、热控、通信和轨道约束冲突。

因此，新的检索模式采用：

```text
规范/手册/指南 -> 约束卡片 -> Agent 设计推理 -> 工具计算 -> 验证规则 -> 报告
```

## 文件结构

```text
doc/raw/                         # 原始资料
doc/extracted/                   # 抽取文本
doc/chunks/chunks.jsonl          # 原文证据段落
doc/indexes/keyword_index.json   # 关键词索引
doc/indexes/vector_index.json    # 向量索引
doc/indexes/constraint_cards.jsonl # 约束卡片索引
```

## 运行命令

```powershell
F:\conda\envs\cubesat_env\python.exe rag\extract_docs.py
F:\conda\envs\cubesat_env\python.exe rag\build_index.py
F:\conda\envs\cubesat_env\python.exe rag\build_constraint_index.py
F:\conda\envs\cubesat_env\python.exe rag\embed_index.py
```

前三步不调用大模型；`embed_index.py` 调用云端 embedding API，会消耗对应额度。

## 检索输出含义

`rag/hybrid_retriever.py` 现在返回两类结果：

- `constraint_results`：从规范、手册、指南、方法论文中抽取的约束卡片，优先给 Agent 使用。
- `local_results`：原文段落证据，只用于追溯上下文和核对来源。

每条结果带有：

- `source_priority`：来源优先级。
- `use_policy`：使用策略。
- `design_copy_risk`：是否有案例复制风险。
- `recommended_use`：建议用途。

## 使用原则

- `standard`、`handbook`、`guide`：可作为约束和验证依据。
- `paper`、`method_paper`：可作为方法参考。
- `design_report`：只能作为案例背景，不允许复制任务架构或参数。
- WebSearch：只用于补充最新信息，必须与本地规范或工程工具交叉验证。
