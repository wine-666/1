# 任务场景配置

多 Agent 工作流通过 `configs/missions/*.yaml` 加载任务场景，而不是在公共代码中固定中心天体、通信距离、轨道周期和报告路径。

## 当前场景

- `lunar_orbiter.yaml`：6U 绕月多光谱观测任务。
- `earth_observation_leo.yaml`：6U 太阳同步低轨地球观测任务。

两个场景共用候选生成、设计空间、工程预算、任务时序、鲁棒性评估、验证反馈和报告 Agent，但分别定义中心天体、任务目标、预算、概念时序、检索词和输出目录。

## 调用方式

```python
from multi_agent import run_mission_design

run_mission_design("lunar_orbiter")
run_mission_design("earth_observation_leo")
```

## 新增场景

1. 复制一个已有的 `configs/missions/*.yaml`。
2. 修改 `scenario.id`，并确保它与文件名一致。
3. 设置唯一的 `scenario.output_root`。
4. 修改任务、预算、运行假设和模式时序。
5. 保证模式时序完整覆盖一个概念轨道周期，且不得重叠。
6. 运行 `tests/evaluate_config.py` 和 `tests/test_mission_profiles.py`。

## 当前边界

当前场景已使用分析级两体圆轨道模型生成地影、目标过境、地面站或外部观测者可见窗口，并由机会窗口调度器自主安排活动。模型仍未包含高阶重力场、摄动、真实太阳星历、地形遮挡、云量预报和地面站运行日历，因此不得作为最终任务分析结果。

## 七天连续规划

每个任务场景可配置 `long_horizon`：

- `duration_days`：连续规划天数，当前基线为 7 天。
- `mission_requests`：目标、窗口源、优先级、任务价值、强制标志、最早时间和截止时间。
- `downlink`：通信窗口源和单次最大下传时长。
- `ephemeris_source`：可选联网星历来源发现配置。

长周期规划保持电池 SOC、存储和数据状态跨轨连续，不在每圈重置。调度按强制任务、优先级、价值和截止时间排序；不可达的非强制任务允许放弃，并在结果中保留原因和价值损失。

联网星历接口默认关闭，以保持离线确定性。需要发现官方星历来源时可设置：

```powershell
$env:EPHEMERIS_WEB_DISCOVERY="1"
```

接口使用既有 `SEARCH_PROVIDER`、`SEARCH_ENDPOINT` 和 API Key。联网结果仅作为 NASA JPL Horizons、SPICE、IERS 等官方来源候选，不会把搜索摘要直接当作数值星历。实际数值星历接入需要后续增加结构化下载、时间尺度、参考系和完整性验证。
