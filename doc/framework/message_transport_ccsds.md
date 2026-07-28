# 可插拔消息传输与 CCSDS 包边界

## 传输接口

`message_transports.py` 定义最小 `MessageTransport.receive()` 协议。运行控制器不依赖具体消息中间件，
当前提供：

- `InMemoryMessageTransport`：确定性测试和进程内集成。
- `JsonLinesMessageTransport`：从追加式 UTF-8 JSONL 文件读取新消息。

`OperationsRuntimeController.poll_transport()` 同时接受标准消息对象和 CCSDS 二进制包。后续 MQTT、
AMQP、Kafka 或任务控制中心连接器只需实现相同 `receive` 协议，不应把代理 SDK 引入规划核心。
需要 ACK/NACK 时使用 `ReliableMessageTransport` 和 `poll_reliable_transport()`；成功确认发生在运行
快照保存之后。

## CCSDS Space Packet 边界

`ccsds_packets.py` 解析 6 字节 CCSDS Space Packet Primary Header，提取版本、包类型、辅助头标志、
APID、序列标志、14 位序列计数和数据长度。进入运行层前必须满足：

1. 版本与配置一致。
2. 实际长度严格等于主头长度字段声明值。
3. 总长度不超过配置上限。
4. APID 已在 `configs/operations_runtime.yaml` 登记。
5. 数据编码和 `message_type` 与 APID 契约一致。

当前 APID `100` 登记为 JSON UTF-8 遥测，APID `200` 登记为 JSON UTF-8 运行事件。14 位序号按
模 `16384` 判断新旧，支持 `16383 -> 0` 合法回绕。未登记 APID、截断包、错误长度、非法 UTF-8
和非 JSON 对象均明确拒绝。

## 安全边界

当前实现只覆盖 Space Packet 主头和已登记 JSON 数据区，不宣称实现完整 CCSDS 协议栈。尚未实现：

- 任务特定辅助头和时间码。
- 分段包重组。
- CRC、校验和、链路层帧和虚拟信道。
- 加密、签名、认证、重放保护和密钥管理。
- CFDP、COP-1、TM/TC Space Data Link 等上层或下层协议。

在接入真实航天器或地面链路前，上述功能必须由经过验证的链路/安全组件完成，不能把 JSON APID
适配器当作飞行通信栈。
