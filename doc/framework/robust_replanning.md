# 鲁棒调度与滚动重规划

## 1. 有界窗口不确定性

长期规划可在任务配置中显式给出窗口和食段不确定性：

```yaml
long_horizon:
  robustness:
    enabled: true
    window_start_delay_min: 1
    window_end_advance_min: 1
    eclipse_margin_min: 1
```

启用后，所有目标和地面站窗口的起点向后移动、终点向前移动；食段在两侧扩展。MILP 只在该
保守环境中建立候选，因此被选择活动在给定边界内仍保持可执行。未提供不确定性时系统返回
`not_requested`，不会擅自使用通用分钟数。

输出 `long_horizon.robustness` 记录名义/鲁棒窗口数量、移除窗口数、三个边界和成熟度。
最终规则 `long_horizon_robustness_gate` 确认用户要求的鲁棒处理已应用；强制任务、能量和数据
是否仍可行由原优化与后验回放门禁负责。

## 2. 滚动重规划入口

`LongHorizonPlanner.replan(...)` 接收：

- 当前任务历元 `elapsed_min`。
- 已完成请求 ID。
- 当前电池 SOC。
- 当前存储量。

规划器移除已完成请求，把剩余请求的最早时间和截止期转换到新历元，使用当前 SOC/存储作为
初始资源，并从真实轨道相位重新生成可见窗口和食段。返回的活动同时包含相对开始时间和任务
历元下的 `absolute_start_min`。

示例：

```python
result = LongHorizonPlanner().replan(
    mission_config,
    elapsed_min=1440,
    completed_request_ids=["eo_equator_mandatory"],
    current_battery_soc_percent=75.0,
    current_storage_gb=0.1,
)
```

## 3. 当前边界

- 当前不确定性是用户给定的确定区间，不是概率分布或蒙特卡洛机会约束。
- 滚动重规划可由 `operations_event_bus.py` 接收可信 SOC、存储、已完成请求和外部机会事件后触发。
- 轨道相位和地球自转随重规划历元推进，但真实星历和预报误差仍需高精度后端。
- 当前不会自动中断正在执行的活动，也没有指令上注、确认和失败恢复状态机。

事件总线当前仍由调用方推送事件；后续可增加遥测解码器、消息代理订阅和概率机会约束。
