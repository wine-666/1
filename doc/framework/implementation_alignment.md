# 泛用卫星设计工具搭建进度对齐报告

## 1. 对齐对象

本报告对齐 `第一周 智能化实操指导 1.0.docx` 中提出的智能化立方星设计系统目标：

```text
理解任务 -> 检索资料 -> 生成初步方案 -> 调用仿真/工程工具
检查约束 -> 输出报告和可追踪工程产物
```

当前项目已经从单次 6U 绕月观测任务产出，整理为可配置的泛用卫星设计工具骨架。

## 2. 当前能力

| 层级 | 当前实现 | 状态 |
|---|---|---|
| 用户输入层 | `configs/missions/*.yaml`、`configs/constraints.yaml` | 已有初版 |
| 知识库层 | `doc/raw`、`doc/extracted`、`doc/chunks`、`doc/indexes` | 已有初版，资料量待扩充 |
| 智能体层 | `multi_agent.py`、`configs/agents.yaml`、`configs/workflow.yaml` | 已有初版 |
| 工具执行层 | CadQuery、质量/功率/链路/推进/热控/姿控估算工具 | 部分完成 |
| 工程数据层 | `configs/subsystems.yaml`、`configs/interfaces.yaml`、`configs/units.yaml` | 已补齐初版 |
| 验证层 | `VerificationAgent`、`configs/verification_rules.yaml` | 部分完成 |
| 输出层 | STEP、Markdown、JSON state/trace、训练样本、预算 CSV | 已有初版 |

## 3. 已完成产物

通用框架：

```text
configs/
rag/
doc/framework/
scripts/
tests/
```

当前具体任务产物：

```text
tasks/lunar_6u_observation/
```

关键输出：

```text
tasks/lunar_6u_observation/docs/latest_multi_agent_report.md
tasks/lunar_6u_observation/outputs/state/design_state.json
tasks/lunar_6u_observation/outputs/state/workflow_trace.json
tasks/lunar_6u_observation/outputs/state/training_samples.jsonl
tasks/lunar_6u_observation/outputs/cad/lunar_6u_observation_with_solar_arrays.step
tasks/lunar_6u_observation/outputs/budgets/*.csv
```

## 4. 对手册交付物的映射

| 手册建议交付物 | 当前对应物 | 状态 |
|---|---|---|
| 知识库资料集合 | `doc/raw` | 初版，后续由用户继续补充 |
| Mission profiles | `configs/missions/*.yaml` | 已完成 |
| `constraints.yaml` | `configs/constraints.yaml` | 已完成 |
| Agent 角色说明 | `configs/agents.yaml`、`doc/framework/multi_agent_workflow.md` | 基本完成 |
| 初始预算表 | `scripts/export_budget_tables.py` 导出的 CSV | 已完成初版 |
| CAD demo | `tools.py` 中的 CadQuery STEP 工具 | 已完成初版 |
| 评审报告 | `latest_multi_agent_report.md` | 基本完成 |
| 训练样本草稿 | `scripts/export_training_samples.py` | 已完成初版 |

## 5. 当前短板

- 热控 Agent 已有一节点热平衡初版，但尚未接入多节点热分析或轨道热环境时序。
- 姿态控制 Agent 已有指向/机动裕度初版，但尚未接入动力学仿真。
- 电子信息系统/星务数据链 Agent 尚未独立实现。
- 风险评估 Agent 尚未独立实现。
- 轨道工具仍是简化推进估算，尚未接入 GMAT、Orekit、poliastro 或 Basilisk。
- 规则库仍偏少，尚未覆盖热、姿态、轨道、结构模态、部署器安全等约束。
- 知识库资料量偏小，但用户已计划后续补充。

## 6. 建议下一步

优先补齐不依赖知识库扩充的工程闭环：

1. 新增轨道 demo：月球近圆轨道周期、简化月食比例、轨道维持 delta-v 占位估算。
2. 把 `verification_rules.yaml` 拆成更细的规则库目录。
3. 让 `DocumentAgent` 引用预算 CSV、接口表和规则检查结果，形成更标准的工程报告。
4. 将热控 Agent 从一节点模型升级为多工况热节点模型。
5. 将 ADCS Agent 从规则检查升级为姿态模式和动力学仿真接口。

## 7. 常用命令

```powershell
F:\conda\envs\cubesat_env\python.exe tests\evaluate_config.py
F:\conda\envs\cubesat_env\python.exe tests\smoke_workflow.py
F:\conda\envs\cubesat_env\python.exe scripts\export_training_samples.py
F:\conda\envs\cubesat_env\python.exe scripts\export_budget_tables.py
```
