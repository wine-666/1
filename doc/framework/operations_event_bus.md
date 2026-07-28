# 运行事件总线与安全增量重规划

## 目标

`operations_event_bus.py` 将任务执行中的外部变化转换为统一、可审计且幂等的状态事件，并调用
`LongHorizonPlanner.replan()` 重建剩余计划。它是设计态工作流和未来实时遥测适配器之间的运行层，
不绑定 Earth、Moon、CubeSat 或特定载荷。

## 事件契约

每个事件包含 `event_id`、`event_type`、`occurred_at_min`、`received_at`、`source`、
`severity`、`payload`、`affected_state_paths` 和 `requires_replan`。当前支持：

- `telemetry_update` / `resource_update`：更新电池 SOC、存储量和已完成请求。
- `ground_station_cancellation`：撤销地面站机会，可显式切换到已有备用站。
- `target_availability_update`：处理云量或目标不可用。
- `conjunction_warning`：插入具有绝对时间窗口的强制轨道规避请求。
- `subsystem_fault`：禁用运行模式并登记降级能力。
- `subsystem_recovery`：解除 FDIR 或故障处置添加的运行模式禁用。

事件按发生时间、严重性和事件 ID 确定性排序。同一 `event_id` 只处理一次；审计账本保存已处理
事件。非关键事件受最小重规划间隔限制，关键事件绕过防抖并立即抢占。

## 发布安全

滚动计划只有在强制请求全部完成且 MILP 后验资源回放通过时返回 `pass`。强制观测目标不可用、
碰撞规避无法插入或资源闭合失败时返回 `blocked`，不得发布旧计划。返回值同时给出
`invalidated_steps`；涉及运行、物理、功率或推进状态时，`requires_full_workflow_refresh` 为真，
调用方必须在形成新的工程设计发布物前重跑这些 Agent。事件层本身不伪装成完整物理再认证。

## WorkflowRunner 接口

完整工作流完成后可调用：

```python
runner.process_operations_events(
    events,
    elapsed_min=1440,
    current_battery_soc_percent=55.0,
    current_storage_gb=0.2,
)
```

事件状态和持久账本分别写入任务目录的：

- `outputs/state/operations_event_state.json`
- `outputs/state/operations_event_ledger.json`

## 当前边界

- 事件由调用方提交，尚未包含 CCSDS 遥测解码器、消息代理或地面云服务订阅器。
- `operations_runtime.py` 已提供 JSON 遥测和外部运行消息适配，但尚未包含二进制 CCSDS 解码器或消息代理驱动。
- 云量和站点取消目前是确定性可用/不可用事件，尚未建立概率机会模型。
- 分系统故障可以使任务模式不可用，但详细故障树、冗余切换和 FDIR 状态机仍待开发。
- 事件重规划直接更新长期运行计划；涉及硬件能力变化时仍须按返回的失效集合执行完整 Agent 刷新。
