# 可靠投递与传输插件

## 插件注册表

`transport_plugins.py` 的 `TransportPluginRegistry` 把传输实现与运行规划解耦。内置插件包括：

- `memory`：进程内可靠队列，用于测试和嵌入式集成。
- `reliable_jsonl`：带持久读取检查点的 JSONL 追加文件传输。
- `mqtt`：基于可选 `paho-mqtt` 的 QoS 消息连接器。

外部连接器可通过 `register(name, factory)` 注册，无需修改 `OperationsRuntimeController`。插件工厂
只接收自身配置，代理地址、主题、凭据和 TLS 文件不能写死在规划代码中。

## ACK/NACK 契约

可靠传输返回 `TransportDelivery`，包含 `delivery_id`、载荷和投递次数。运行控制器遵循：

1. 接收一批 delivery，但不立即确认。
2. 完成 CCSDS/JSON 解析、遥测门禁、FDIR、事件处理、重规划和快照保存。
3. 全批成功后逐项 `acknowledge`。
4. 任一异常时逆序 `reject(requeue=True)`，保持原消息顺序并等待重投。

因此，ACK 表示运行状态已经持久化，而不只是网络层收到字节。事件总线仍使用 `event_id` 幂等，
即使进程在状态保存与 ACK 之间失败，代理重投也不会重复执行同一事件。

## JSONL 检查点

`ReliableJsonLinesMessageTransport` 只有在整个读取批次全部确认后才原子更新检查点。任何拒绝都会保留
旧偏移和重试次数，进程重启后重新读取该批次。超过配置次数的坏消息进入死信记录并推进批次，
避免永久阻塞后续消息。

## MQTT 连接器

`MqttMessageTransport` 支持主题订阅、QoS、TLS、用户名密码、JSON 或 CCSDS 载荷，以及本地 NACK
重投。它要求 `paho-mqtt` 提供手动确认接口；不满足时拒绝启动，避免把自动 ACK 误称为可靠处理。

当前 Python 3.11 环境已安装 `paho-mqtt 2.1.0`，连接器完成离线实例化验证，但未进行真实代理
联调。接入前需由用户确定代理产品、地址、主题、QoS、TLS/认证策略和凭据存储方式。

## 失败策略与死信

`delivery_failure.py` 提供可配置最大尝试次数、指数退避、最大延时和 JSONL 死信存储。默认三次
尝试，退避为 1、2、4 秒并受 30 秒上限约束。达到上限后消息不再重投，死信记录保存 delivery ID、
次数、错误类型、错误文本、载荷格式和 SHA-256。为避免泄露遥测、凭据或任务数据，默认不保存原始
载荷；只有任务安全策略明确允许时才能启用 `include_payload`。

## 当前限制

- 当前死信是本地 JSONL 审计文件，不是独立高可用死信主题。
- JSONL 适合本机交换和回放，不是多消费者分布式队列。
- MQTT 本地重投在当前进程内有效；跨进程重投依赖代理 QoS 会话和手动 ACK 行为。
- 尚未完成真实 MQTT broker、网络中断、会话恢复和 TLS 证书轮换测试。
