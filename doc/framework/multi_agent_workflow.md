# 多 Agent 工作流说明

## 1. 设计思想

当前系统不把多个 Agent 的执行顺序写死在代码里，而是采用：

```text
configs/ 定义 Agent、任务、约束、工作流和评审规则
multi_agent.py 按 workflow.yaml 调度 Agent
tools.py 提供确定性工程计算和 CAD 建模
rag/ 提供本地 RAG 与百炼 WebSearch
VerificationAgent 按规则评审
DocumentAgent 生成报告
```

这样后续更改任务、增加 Agent、禁用某个 Agent、调整输出路径时，优先改配置。

## 2. 核心配置

```text
configs/agents.yaml              # Agent 角色、目标、工具、默认检索问题
configs/workflow.yaml            # Agent 执行顺序、启用状态、依赖、输出 key
configs/missions/*.yaml         # Configured mission profiles and engineering budgets
configs/constraints.yaml         # 系统级约束
configs/verification_rules.yaml  # 规则化评审条件
configs/model_api.yaml           # 模型、embedding、搜索 API 路径
```

## 3. 当前任务输出

当前 6U 绕月观测任务的输出集中在：

```text
tasks/lunar_6u_observation/
```

主要文件：

```text
tasks/lunar_6u_observation/docs/latest_multi_agent_report.md
tasks/lunar_6u_observation/outputs/state/design_state.json
tasks/lunar_6u_observation/outputs/state/workflow_trace.json
tasks/lunar_6u_observation/outputs/state/training_samples.jsonl
tasks/lunar_6u_observation/outputs/cad/lunar_6u_observation_with_solar_arrays.step
```

## 4. 如何增加一个 Agent

1. 在 `multi_agent.py` 中新增一个 Agent 类，实现 `run(context)`。
2. 在 `AGENT_REGISTRY` 注册，例如：

```python
"thermal": ThermalAgent
```

3. 在 `configs/agents.yaml` 增加 Agent 描述。
4. 在 `configs/workflow.yaml` 增加 step：

```yaml
- id: thermal
  agent: thermal
  enabled: true
  depends_on:
    - power
    - structure
  output_key: thermal
```

5. 如需自动评审，在 `configs/verification_rules.yaml` 增加规则。

## 5. 如何积累训练样本

当前系统先不直接训练模型，而是积累可审查样本：

```powershell
F:\conda\envs\cubesat_env\python.exe tests\smoke_workflow.py
F:\conda\envs\cubesat_env\python.exe scripts\export_training_samples.py
```

生成的 `training_samples.jsonl` 是未人工审查草稿，字段 `review_status` 为 `raw_unreviewed`。后续应由人工或评审 Agent 标注为：

```text
approved
needs_revision
rejected
```

只有 `approved` 样本才适合进入微调或正式评测集。
