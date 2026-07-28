# 专业 Agent 实时协商与物理约束

## 跨专业耦合闭环

`CrossDomainCouplingAgent` 在协商完成后、物理门禁之前统一同步派生量：

- 通信射频功率通过功放效率和平台电子功耗转换为母线输入功率。
- 通信设备电气损耗转换为废热并进入热控热工况。
- 推进剂质量与贮箱/推力器硬件质量共同形成推进分系统质量。
- 分系统质量和概念组件位置形成质心、推力轴偏移和主惯量。
- 物理 Agent 对派生量一致性、干质量、质心、推力轴和正惯量执行否决检查。

耦合结果独立保存到 `outputs/state/cross_domain_coupling.json`，并写入设计报告。当前质量属性来自组件包络点质量模型，属于概念设计级反馈，不替代详细 CAD 材料属性或有限元质量属性提取。

## 观测载荷性能闭环

`ObservationPerformanceAgent` 将轨道高度、焦距、像元尺寸、口径、曝光时间、姿态抖动和探测器规模统一映射为：

- 地面采样距离与衍射极限。
- 沿轨运动模糊与视轴抖动模糊。
- 实现地面分辨率和横向幅宽。
- 行频、原始数据率和压缩数据率。
- 扩展源光子计数信噪比、满阱占比与量化能力。
- 光学、探测器、运动模糊和抖动共同形成的 Nyquist 系统 MTF。
- 口径派生载荷质量、处理速率派生功耗，以及载荷电耗向热控的耗散反馈。

压缩数据率会实时回写任务时序，随后由存储、下传、电源和长周期规划重新闭合。分辨率不满足时，载荷 Agent 可在设计空间内调整焦距、口径、曝光和抖动估计，但不得修改用户给出的目标分辨率。

系统在中央候选设计闭环之后、专业复算之前执行多轮协商。

```text
DesignLoopAgent
→ SharedDesignBus revision 0
→ 专业 Agent 并行形成 finding / approval / patch
→ PhysicsConstraintAgent 执行物理守恒门
→ DesignSpace 校验并回写合法 patch
→ SharedDesignBus revision + 1
→ 所有专业 Agent 基于新修订重新计算
→ 达成共识或达到轮数/边界限制
→ 最终专业 Agent 复算
→ VerificationAgent
→ 仅在全部通过时发布报告
```

## 消息协议

每条协作消息包含：

- `round_number`
- `sender`
- `message_type`：`finding`、`approval` 或 `veto`
- `finding_id`
- `severity`
- `summary`
- `affected_interfaces`
- `patches`
- `design_revision`

任何参数修改必须通过 `DesignSpace.apply_patches`，不能绕过白名单、数值边界、置信度和动态有效边界。

## 当前参与协商的专业 Agent

- 质量 Agent
- 电源 Agent
- 通信 Agent
- 轨道推进 Agent
- 热控 Agent
- 姿控 Agent
- 任务运行 Agent
- 物理约束 Agent

## 物理约束 Agent

`PhysicsConstraintAgent` 当前检查：

- 分系统质量为正且质量账本可计算。
- 单轨电能总线守恒。
- 电池充放电储能守恒。
- 电池能量不低于零且不超过容量。
- 数据生成、下传、存储和溢出守恒。
- 工作温度不低于绝对零度。
- 发射率和吸收率位于物理范围。
- 火箭方程输入位于有效域。
- 轨道周期为正。

物理 Agent 对违规设计输出 `veto`，最终验证规则 `physics_conservation_gate` 会阻止报告发布。

## 当前边界

物理门目前仍是概念级集中参数模型，尚未覆盖连续动量守恒、六自由度动力学、结构应力/应变、热网络瞬态、流体管路、真实电路和电磁兼容。后续详细设计需要把这些高保真求解器接入同一消息协议。
