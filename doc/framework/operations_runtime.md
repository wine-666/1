# 遥测适配、运行快照与基础 FDIR

## 分层结构

`operations_runtime.py` 位于原始消息源和 `OperationsEventBus` 之间，包含：

- `TelemetryMessageAdapter`：校验消息、数据质量、单位和合理数值范围，输出统一遥测事件。
- `OperationsMessageAdapter`：把地面系统或外部服务消息转换为统一运行事件。
- `RuntimeSnapshotStore`：以临时文件替换方式原子保存运行状态、源序号和 FDIR 状态。
- `FdirStateMachine`：根据任务已声明的电池最低 SOC 和存储容量进入降级或安全态。
- `OperationsRuntimeController`：完成消息排序前校验、快照合并、FDIR 派生和事件总线调用。
- `MessageTransport` 与 `CcsdsSpacePacketAdapter`：提供可插拔取消息接口和严格主头/APID 边界。

## 遥测消息

当前适配器接受 JSON 对象，不直接假设具体总线或 CCSDS 包版本。消息至少包含
`message_type=telemetry`、`message_id`、`source`、`sequence`、`occurred_at_min` 和
`measurements`。字段映射、允许质量标志和单位定义在 `configs/operations_runtime.yaml`。

当前规范化字段是电池 SOC 和已用存储量，支持 `ratio -> percent`、`byte -> GB` 和
`MB -> GB`。未知测量字段被忽略；已登记字段若质量无效、单位不支持或越过物理输入范围则拒绝，
不能静默进入规划器。每个源的序号必须单调增加，重复或过时消息记录为拒绝项。

## FDIR 边界

基础 FDIR 规则位于 `configs/operations_runtime.yaml`，每条规则显式给出测量字段、操作符、任务配置
阈值路径、优先级、目标状态、严重性和模式动作。当前不虚构具体电芯、载荷或航电故障阈值：

- SOC 到达任务配置的 `minimum_battery_soc_percent` 时进入 `safe`。
- 存储达到任务配置的 `storage_capacity_gb` 时进入 `degraded`。
- 资源恢复后生成 `subsystem_recovery`，解除 FDIR 添加的运行模式禁用。

安全态默认禁用模式来自配置，不写死在算法中。当前配置只禁用 `payload_imaging`，保留平台生存
和必要通信能力。禁用强制任务后计划会返回 `blocked`，防止发布物理上不可执行的旧计划。

## 使用方式

```python
result = runner.ingest_operations_messages(messages, elapsed_min=1450)
```

调用方必须将 `result["event_bus"]["updated_mission_config"]` 作为下一次运行输入，才能继承站点取消、
目标不可用、运行窗口和模式禁用等状态变更。持久快照位于
`outputs/state/runtime_snapshot.json`，事件审计仍位于 `operations_event_ledger.json`。

## 当前限制

- 已实现 CCSDS Space Packet 主头和 APID JSON 边界，但尚未实现辅助头、分段、CRC、认证或链路层。
- 尚未连接 MQTT、AMQP、Kafka 或任务控制中心消息代理。
- FDIR 是资源边界状态机，不替代详细故障树、冗余管理、部件级健康估计和飞控认证软件。
- 当前快照由单进程原子替换保护，尚未提供多进程锁或分布式一致性。
