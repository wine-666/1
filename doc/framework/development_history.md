# 重要开发历史

## 2026-07-24 - Workflow v0.30.0 data harness and EMC partitioning

The endpoint-resolved routing baseline was extended to high-speed product data links and physical EMC lane allocation. Product evidence now establishes data demand and connector lane capability, while explicit engineering assumptions define protocol efficiency, cable construction, connector envelope, and class-to-class separation. CAD creates connector solids and verifies pairwise tray separation, so an abstract EMC margin can no longer pass while incompatible harnesses occupy the same physical lane.

## 2026-07-24 - Workflow v0.29.0 endpoint-resolved routing

The routing baseline moved from scalar route envelopes to endpoint-resolved CAD centerlines. Physics still uses a conservative declared length before CAD, while CAD resolves packed component centers and must prove that the actual orthogonal route fits within that allocation. Support locations, material distinctions, and thermal-contact resistance were added as release gates. This preserves workflow directionality and avoids duplicating the CAD packing algorithm inside the routing Agent.

## 2026-07-24 - Workflow v0.28.0 cross-domain route closure

The product-integration chain was extended from installed mounting interfaces to physical electrical, fluid, and thermal networks. The new transaction deliberately runs before CAD so failed ampacity, voltage drop, feed pressure, bend radius, or thermal-contact evidence blocks geometry publication instead of becoming a report-only finding. Evidence-derived thermal contacts are then injected into the transient thermal conductance matrix, and CAD verifies that corresponding route corridors and physical route components exist. The implementation is task-independent; its end-to-end proof uses only an isolated synthetic benchmark and preserves all formal mission fingerprints.

本文按时间顺序记录当前会话仍可追溯的重要设计决策和代码演进。它不是逐命令日志，而是新会话
恢复工程意图时必须保留的历史背景。

## 阶段 1：月球 CubeSat 多 Agent MVP

项目最早以 6U 绕月观测 CubeSat 为演示任务，建立了任务、质量、功率、通信、推进、热控、
姿态、结构 CAD 和总体验证 Agent。早期配置中的 U 数、质量上限和功率范围主要用于限制
MVP 搜索空间，并不是通用航天器设计规律。

这一阶段形成了：

- 配置驱动的 `multi_agent.py` 工作流。
- 工程计算工具和 CadQuery STEP 输出。
- 月球任务配置和初始总体设计报告。
- 本地知识检索与联网搜索接口。

## 阶段 2：知识库向量闭环和显式准入

早期知识抽取、关键词索引和向量索引并未形成稳定的全流程。随后完成了：

- PDF、Word、文本抽取。
- 知识切块、关键词索引、向量索引和约束卡。
- `doc/document_manifest.yaml` 显式准入清单。
- `doc/production_raw` 生产资料目录。
- `doc/case_quarantine` 完整型号案例隔离目录。
- staging 构建、验收和正式提升流程。

关键决策是：不先移动旧文件，而是先让抽取和索引脚本支持新目录与显式清单，避免文件迁移
破坏 chunk ID、约束卡 ID 和设计变量证据引用。

用户只负责放置资料和提供必要元数据，其余抽取、索引、embedding、验收和提升由工作流完成。

## 阶段 3：任务需求编译与自主设计闭环

增加 `requirements_engine.py` 和 `user_mission_design.py`，让自然语言需求能够生成任务配置、
需求记录、缺口和冲突，并进入多 Agent 工作流。

增加：

- 需求到配置路径的追踪。
- 候选架构和设计变量白名单。
- AI 提案与确定性提案双模式。
- 提案置信度、边界和无变化拒绝。
- 鲁棒性抽样和反馈调整。
- 需求—验证可追踪状态。

大模型只负责提出候选修改，不能越过工程计算和验证门禁。

## 阶段 4：多 Agent 协商和物理约束 Agent

用户明确要求专业 Agent 自组织协商、实时传递设计输入并建立完整反馈。随后实现：

- `SharedDesignBus` 共享设计状态。
- 专业 Agent 多轮 finding、patch、approval 和 veto 消息。
- 跨域耦合 Agent 同步通信功率、废热、推进质量、质心和惯量。
- `PhysicsConstraintAgent` 对物理和守恒问题拥有否决权。
- 任务时序、长期规划、姿态动力学和太阳能耦合。

系统不再只按固定顺序生成互不相关的子系统报告，而是能够接受补丁、重新计算和再次协商。

## 阶段 5：代码清理和编码策略

项目曾出现历史中文乱码和重复旧版本。清理原则确定为：

- 内部沙盒、计算代码、配置键和 Agent 契约优先使用英文 ASCII。
- 中文保留在用户需求和用户输出端。
- PowerShell 读取中文必须指定 UTF-8。
- 删除没有用途的平行旧版本，避免同一模型存在多个实现。
- 增加 `scripts/check_text_encoding.py`。
- 将测试分成 quick、core、full 三层，缩短日常开发反馈时间。

## 阶段 6：工程仿真环境接入

为深化工程模型，配置并接入：

- GMAT：轨道数值传播交叉检查。
- Gmsh：结构网格。
- CalculiX：结构有限元求解，由 PrePoMax 安装提供。
- ANSYS 2024 R2：登记为最终热/结构高保真验证后端，日常默认关闭。

软件和运行缓存统一放在 F 盘配置路径，避免占用 C 盘。当前路径以
`configs/simulation.yaml` 为准，不依赖对话记忆中的旧位置。

## 阶段 7：阶段性 LEO 通信卫星与 CAD 校正

曾使用近地通信和遥测任务运行完整工作流，以检验报告和 CAD。用户指出多个重要问题：

1. 12U 不应按高度无限叠加，传统参考包络应约为 `30 x 20 x 20 cm`。
2. 实际 LEO 通信卫星不应被 12U 包络限制。
3. 推进系统体积、质量和功率必须与平台及任务 Delta-v 对应。
4. 材料不能全部视为同一种金属，否则结构一阶频率虚高。
5. 设计报告格式应参考总体设计报告结构，但不能复制案例型号内容。

这些反馈推动项目从“CubeSat 包络设计”转向“性能驱动的通用平台设计”。

## 阶段 8：删除历史质量、体积和功率上限

确认早期分系统质量上限来源只是 6U 月球 MVP 安全栏，并非工程标准。完成以下修改：

- 分系统质量变量允许 `maximum: null`。
- 太阳翼功率和电池容量允许无静态上限。
- 通信任务关闭质量和体积发布门禁。
- 删除超质量后所有分系统统一减重 5% 的策略。
- 平台按设备体积、功率密度、推进剂和包装率反推尺寸。

用户指定的质量或体积限制仍然可以进入任务配置并作为硬约束。

## 阶段 9：推进瞬态、材料和结构真实性

新增 `propulsion_transient.py`：

- 火箭方程。
- 质量流率。
- 单次机动推进剂。
- 燃烧时间和机动窗口。
- 电能和热能事件。
- 全寿命 Delta-v 和推进剂储备。

推进剂随后改为随平台干质量、任务 Delta-v、储备和设计裕度自动迭代定容。

新增 `materials.yaml` 和 `material_model.py`，将材料、接头效率、开孔、承载覆盖和边界柔度
分开建模，不再使用单一高刚度金属实体。

## 阶段 10：可扩展多波束通信模型

知识库和软件都偏向月球/CubeSat，导致早期 LEO 通信设计过小。为此新增
`communications_capacity.py`，由以下指标驱动平台：

- 聚合容量。
- 单波束带宽和频谱效率。
- 频率复用。
- 活动波束数量。
- RF 输出功率和功放效率。
- 数字处理功率。
- 天线口径面积。
- 散热器面积和太阳翼功率。

该模型使通信验证平台自然增长到约 31 kg 和 105.84 L，而不是强制套用 12U。这个数值只是
一次 LEO 通信回归结果，不是通用卫星基线。

同时修复：

- 热控 Agent 错误地把 1.0 m2 散热器减到 0.6 m2。
- 推进轴固定在几何原点导致质心对准失败。
- 旧测试把燃烧时间写死为小于 10 秒。

## 阶段 11：任务族路由和通用天体环境

新增：

- `mission_routing.py`。
- `configs/mission_families.yaml`。
- `celestial_environment.py`。
- `configs/celestial_bodies.yaml`。

任务族、中心天体、性能模型、知识查询和参与 Agent 由配置决定。Earth、Moon、Mars 的物理
常数和 GMAT 名称由统一注册表管理，删除了多个模块中的重复硬编码。

月球配置保留更通用的 `planetary_observation`，没有被缩窄为只能处理月球型号。

## 阶段 12：能力组合和动态 Agent 执行图

项目从“任务族选择”进一步升级为“能力组合”：

- `scenario.requested_capabilities` 可以增加通信中继等能力。
- active Agents 由能力契约计算。
- 执行计划记录激活原因、依赖输入和输出状态。
- 不适用 Agent 生成 `not_applicable`。
- `CapabilityResourceArbitrator` 检查同时运行时的姿态冲突。
- 可选共享资源包络检查功率、热和数据需求。
- 冲突在知识检索、CAD 和仿真之前即时否决。

“地球观测 + 通信中继”自然语言任务已经通过完整闭环。当前仍限制一个主要载荷模型，避免
多个载荷同时覆盖 `budgets.payload`。

## 阶段 13：2026-07-21 知识库补充

最新一轮新增 10 份资料：

- 8 份生产资料，覆盖模块化开放卫星架构、多功能接口、SpaceWire、SpaceFibre、SpaceVPX、
  电源 LCL 和深空通信。
- 1 份 SpaceOps 地面站案例，保持 `evaluation_only`。
- 1 份无法识别来源的扫描件，保持 `review_required`。

正式知识库更新为：

- 31 份生产文档。
- 11,964 分块。
- 1,220 约束卡。
- 11,964 个 1,024 维向量。

所有知识库脚本最终统一使用项目 Python 3.11。加密 CCSDS PDF 使用已有可信文本回退，不允许
无提示跳过。提升脚本增加了安全的 `--help` 和 `--dry-run`。

## 阶段 14：命名空间化多主载荷联合闭环

为解决多个主要性能模型共同覆盖 `budgets.payload` 的问题，新增：

- `budgets.payloads.<model_name>` 独立载荷预算命名空间。
- `PayloadPortfolioEvaluator`，分别运行各主要载荷模型并聚合质量、功率、废热、数据率、
  通信配置、散热器面积和太阳翼需求。
- 路由安全检查：只有所有主要模型都具备显式命名空间时才允许组合。
- `budgets.payload` 主载荷兼容接口，保证原有单载荷任务不改变行为。
- 自然语言“地球观测 + 宽带通信载荷”编译和完整闭环回归。

同时修复短轨道周期末端可能生成一分钟姿态段的问题：可配置的最短末段会并入前一任务模式，
避免要求大角度机动却没有足够稳定时间。双主载荷回归达到协商、姿态动力学、热、物理和发布
验证全部通过；该结果仅用于软件回归，不是通用卫星设计基线。

## 阶段 15：多载荷接口与联合运行证据闭环

新增 `payload_interfaces.py` 和 `PayloadInterfaceAgent`，把多主载荷从标量预算组合推进到接口级
初步闭环：

- 安装面积由反推后的平台横截面、可用甲板数和面积利用率计算，不增加固定卫星体积上限。
- 安装点数量、单点刚度和载荷质量形成简化固有频率检查。
- 母线电压、馈电效率、设计电流密度、导体密度和路径系数形成线束截面、质量与损耗核算。
- 每个载荷的原始数据率与分配通道容量独立比较。
- EMC 裕量和必须同时运行的载荷组形成明确门禁及分时运行约束。
- 每个载荷输出配置路径、性能结果路径、成熟度和检查证据。

接口线束质量、馈电损耗和废热回写载荷组合预算；工作流增加独立状态文件和最终发布规则。
自然语言双主载荷确定性完整闭环全部通过，本轮回归接口质量约 `0.095 kg`、损耗约 `10.82 W`，
仅用于软件与工程逻辑回归，不是通用硬件基线。

## 阶段 16：载荷运行模式矩阵与联合时序闭环

新增 `payload_modes.py` 和 `PayloadModeMatrixAgent`：

- 光学成像和多波束通信载荷不再共用一个抽象 `payload_imaging` 模式。
- 每个载荷模式携带姿态目标、真实载荷功率、废热、压缩/原始数据率和稳定性门禁。
- 编译阶段提供保守占位模式，载荷性能闭合后自动替换为解析模式，避免设计循环顺序依赖。
- 机会调度器保留模式元数据，时间域模型逐载荷统计数据生成并使用逐模式功率。
- 瞬态热模型读取逐模式载荷废热，姿态动力学按光学目标或通信服务区分别求解。
- 同时运行组必须通过接口许可和共同姿态检查，否则明确拒绝。

自然语言双载荷回归在 24 小时内分别安排光学 `90 min`、通信服务 `45 min` 和下行 `45 min`，
未调度机会为 0；光学和通信分别生成约 `3.039511 GB` 与 `0.339211 GB`。这些数值只属于当前
回归轨道、目标和机会窗口，不是任务基线。

## 当前下一步

推荐下一开发周期：把当前优先级贪心机会调度升级为约束优化，联合最大化任务价值并约束电池、
存储、姿态转换、热状态、下行和必须完成时限；同时保留确定性可解释求解与失败证据。

## 阶段 17：百公斤级高分辨率对地观测实任务测试

为验证通用工作流不受 CubeSat、月球或通信任务绑定，建立 550 km SSO、1 m GSD 的
数百公斤级对地观测阶段任务。设计继续遵循“无继承质量/体积硬上限、先物理闭合、再优化湿质量”。

本阶段新增和验证：

- 光学性能反推可生成约 72.7 kg、404.4 W 的大口径载荷，而不是沿用 CubeSat 固定预算。
- 公开联网证据用于平台尺度、轮系、星敏感器、太阳翼和材料能力边界；不把搜索结果当作
  已鉴定采购型号。
- 主结构采用铝/CFRP/蜂窝等效模型，载荷采用 CFRP 光机基准与铝电子学均匀化模型；
  连接、开孔、覆盖和边界柔度通过显式折减进入结构筛选。
- 解析一阶模态为 44.594 Hz，CalculiX 质量等效连接主舱为 34.937 Hz，避免恢复全金属、
  高刚度导致的虚高频率。
- 完整 STEP 通过 Gmsh 可网格化检查；静力和模态仍使用连接等效主舱，不虚构完整装配应力。
- CAD 光学包络由 450 mm 任务口径驱动，不再使用 64 mm 小卫星默认遮光筒。
- 生成中文详细设计报告、Word 报告、28 实体 STEP、完整设计状态和外部 FEM 工件。

当前总质量为 344.822 kg，主舱体为 1150 x 950 x 1350 mm。展开太阳翼因 16 m2 总有效面积
和当前窄长双翼表示形成约 33.2 m 跨度；后续需要多折叠板、铰链和发射收拢构型优化。下一工程
深化重点是光机铺层与安装、详细连接 FEM、推进/电池/航电产品选型和最终 ANSYS 交叉验证。

## 阶段 18：长期任务约束优化与发布门禁

长期任务规划从“按优先级依次占用第一个可用窗口”升级为可解释的混合整数线性优化。优化器从
任务窗口产生候选开始时间，联合选择请求和自动下行活动，并最大化任务价值。强制任务由等式约束
保证，避免百万级惩罚权重造成的数值尺度问题。

当前硬约束覆盖：任务唯一性、最早时间、截止期、窗口可见性、活动互斥、姿态转换、增量能量、
存储上下界、下行容量、最终数据积压和任务显式热时长。所有优化结果必须通过原分钟级资源模型
回放；回放失败时最终发布门禁拒绝计划。求解器失败会留下状态并显式使用旧贪心回退。

为保持运行效率，设计空间的多候选迭代仍使用快速可行性筛选，最终 LongHorizon Agent 才运行
MILP。Earth 7 天任务达到全部价值，Moon 任务自动舍弃没有可见窗口的北部可选目标，同时完成
强制任务和可执行南部目标。25 项快速回归和端到端工作流通过。

下一阶段应建立共享状态字段到 Agent 的依赖图、内容哈希缓存和失效传播，使设计修改触发局部
重算；随后再把长期热状态、滚动时域重规划和不确定窗口鲁棒性加入优化器。

## 阶段 19：Agent 增量执行和缓存审计

新增任务目录级增量执行机制。缓存不保存平行设计状态，而是保存输入任务配置快照、工作流版本、
核心源码/配置指纹和每个步骤输出哈希。任务配置变化先映射到直接受影响步骤；步骤重算后只有输出
内容真正变化才向依赖图下游传播。

为保证安全，未知配置路径、工作流版本变化、核心 Python/RAG/YAML 变化会触发全量重算。STEP、
Gmsh 网格、CalculiX 输入和结果等关键产物必须存在，否则对应缓存不可复用。报告步骤依赖全部
前序状态，而不是只依赖最终验证状态。

标准月球工作流无变化增量运行实现 25/25 步骤缓存命中，报告与全量运行一致。局部修改长期规划
周期只触发长期规划、验证和文档三个步骤，恢复原配置后仍保持发布验证通过。该能力解决了后续
频繁流程测试中的主要重复计算开销。

下一阶段优先为外部求解器增加文件版本指纹，然后开展滚动时域和窗口不确定性鲁棒优化。

## 阶段 20：外部求解器证据与鲁棒滚动规划

工程仿真和增量缓存新增外部工具完整文件指纹。活动结果指纹仅包含启用且参与当前结果的 GMAT、
Gmsh 和 CalculiX；PrePoMax GUI 与禁用的 ANSYS 作为库存证据记录。这使二进制替换能够精准失效
工程仿真，又避免无关工具变化造成全流程重算。

长期规划增加有界窗口不确定性：任务可以显式收缩窗口两端并扩展食段，MILP 在保守环境上求解。
同时增加滚动重规划入口，可从新任务历元、当前 SOC、存储量和已完成请求恢复剩余计划，轨道相位
和地球自转时间随新历元推进。

Earth 回归在三项 1 分钟边界下保持全部任务价值和资源闭合；第 1440 分钟重规划能够继续完成剩余
东、西目标。当前边界仍是确定区间和调用方提供的状态，下一阶段应接入事件总线和概率机会约束。

## 阶段 21：事件驱动运行状态与安全增量重规划

新增统一运行事件契约和 `OperationsEventBus`。电池、存储、已完成任务、地面站取消、目标云量、
碰撞规避和分系统降级现在能够形成确定性状态变更，并触发已有滚动规划器。碰撞规避不借用地面
可见窗口，而是使用任务历元中的显式绝对时间运行窗口插入强制推进模式。

事件账本按事件 ID 幂等去重，批次按发生时间和严重性排序；非关键重规划支持最小间隔防抖，关键
事件立即抢占。事件处理返回精确 Agent 失效集合；若运行、功率、物理或推进状态变化，会明确要求
完整工作流刷新，避免把长期调度更新误称为分系统物理再认证。强制任务因事件不可行时发布状态为
`blocked`。当前边界是调用方推送事件和确定性机会状态，下一阶段应补充消息/遥测适配器、FDIR
状态机和概率机会约束。

## 阶段 22：遥测消息适配、运行快照与基础 FDIR

新增 `operations_runtime.py`，将原始 JSON 遥测和地面运行消息标准化为统一事件。适配器对源序号、
数据质量、单位和数值范围进行门禁；电池比例与存储字节可转换为规划器使用的百分比和 GB。运行
快照以原子文件替换方式保存资源值、已完成请求、消息源序号和 FDIR 状态。

基础 FDIR 只读取任务明确声明的最低 SOC 和存储容量。SOC 触底进入安全态，存储满进入降级态，
并通过可逆运行模式禁用触发重规划；资源恢复后生成恢复事件解除禁用。强制任务因安全态不能执行
时发布被阻断。该能力不是飞控认证 FDIR，后续仍需二进制 CCSDS 解码、消息代理、故障树、冗余
管理和部件级健康估计。

## 阶段 23：可插拔传输、CCSDS 包边界与 FDIR 动作表

运行层新增最小消息传输协议、进程内队列和 JSONL 追加文件实现。规划核心不依赖 MQTT、AMQP 或
Kafka SDK，后续连接器只需实现统一接收方法。`CcsdsSpacePacketAdapter` 严格解析 CCSDS 主头、
声明长度、APID 和 14 位序列计数，只有已登记 APID 的 JSON 数据区可以进入现有遥测/事件适配器；
序号门禁支持合法回绕。

FDIR 从硬编码判断迁移到显式规则表，每条规则包含任务阈值路径、优先级、状态、严重性和动作。
当前实现仍不是完整 CCSDS 或飞控安全栈：辅助头、分段、CRC、链路帧、认证加密、消息代理驱动、
故障树和冗余管理仍待开发。

## 阶段 24：传输插件注册与可靠 ACK/NACK

新增可靠 delivery 契约。运行控制器只有在消息解析、FDIR、事件处理、重规划和快照保存全部成功后
才确认消息；任一异常会逆序 NACK 并重投。进程内队列记录投递次数，JSONL 传输使用原子持久检查点，
重启后可从未确认批次继续。事件 ID 幂等保护状态保存后、网络确认前崩溃造成的重复投递。

新增传输插件注册表和可选 MQTT 连接器。MQTT 要求支持手动 ACK 的 `paho-mqtt`，否则拒绝启动。
当前项目 Python 环境尚未安装该可选依赖，也未配置真实 broker，因此不能声称已完成网络联调。
后续应增加重试上限、退避、死信队列，并在用户确定代理和安全策略后开展真实 MQTT 测试。

## 阶段 25：失败退避、死信隔离与 MQTT 依赖就绪

可靠投递增加最大尝试次数、指数退避和最大延时。进程内队列、JSONL 和 MQTT 本地重投都遵守
`retry_after_seconds`；JSONL 将重试次数与读取偏移一起持久化。达到上限的消息写入死信审计并从
主队列移除，防止单条坏消息无限阻塞。死信默认只保存错误元数据和载荷 SHA-256，不保存原始遥测。

项目 Python 3.11 环境已安装 `paho-mqtt 2.1.0`，MQTT 插件完成无需网络的构造和手动 ACK 能力
验证。由于尚未提供 broker、主题、TLS 和认证参数，本阶段没有声称完成真实 MQTT 联调。

## 阶段 26：时序驱动平台再定容与大型对地观测任务修正

工作流在载荷模式矩阵之后增加平台再定容阶段。新阶段根据真实任务时序的平均负载、最大连续能量
回撤、食段、效率与寿命裕量计算太阳翼和电池，不再把静态全负载和人工种子当作最终能源需求。随后
重新执行物理尺寸、推进剂、质量、质心、惯量和跨域耦合，保证 CAD 与仿真读取更新后的设计状态。

CAD 太阳翼由固定 500 mm 宽的双侧超长单板改为受最大翼宽和最大单段长度约束的多段折叠构型，
同时增加内部关键设备包含门禁。推进剂箱和飞轮组采用合理长宽比的等效包络。大型对地观测回归从
344.822 kg、16 m² 阵面、约 33 m 展开跨度收敛至 285.875 kg、6.25 m² 阵面和每翼约
3.882 m 的三段构型。

完整任务运行、33 项快速回归、端到端冒烟和 UTF-8 编码检查通过。当前边界仍是包络级装箱和
质量等效 FEM；部件碰撞、收拢状态、铰链释放机构、连接接触和飞行鉴定分析尚待后续深化。

随后根据阶段 CAD 审查修复主推力器喷管尺寸：旧模型将所有任务硬编码为 `Ø14 × 18 mm`。新模型
读取推力与比冲，生成喷管出口、喉部、安装法兰和舱内推力室，并增加推力缩放、长径比与膨胀比
检查。5 N 回归的喷管出口直径为 58.541 mm、长度为 79.030 mm，内部包含门禁继续通过。

## 阶段 27：内部装箱、收拢太阳翼与机构包络深化

新增分区装箱器，以明确的设备尺寸、舱壁、推力室、载荷包络和最小间隙安排电池、航电、飞轮、
贮箱与推进控制模块。大型平台采用下部层叠电源/航电、中部飞轮和两侧推进设备、上部载荷舱的布局，
核心设备 AABB 碰撞和 12 mm 间隙进入发布门禁。较小平台空间不足时使用横向配对加纵向控制模块
堆叠，不再产生零长度管路或未解析重叠。

太阳翼分段同时满足展开最大段长与主舱侧壁收拢高度。大型对地观测构型由每翼三段改为四段，
单段 964.506 mm、收拢堆厚度 22 mm，并自动输出独立收拢 STEP。根部铰链销、双耳支架、驱动器、
折叠铰链和压紧释放装置均获得接口包络。

推进与结构细节新增设备角支架、四层内部甲板、贮箱支撑环、阀组和绕开飞轮的三段管路。完整任务
展开构型包含 81 个体，收拢构型包含 83 个部件；Gmsh、CalculiX 和最终发布验证通过。当前仍是
AABB 装箱和接口包络，实体碰撞、维护空间、预紧连接、管路流阻及机构内部件仍待深化。

阶段结束后的独立 STEP 审查发现太阳翼铰链与收拢电池片工作平面方向错误，声明包络正确但实体
方向不一致，使收拢宽度虚增至 2115.506 mm。修正后收拢包围盒为 1180 × 954 × 1479.030 mm，
并新增实体轴向包围盒与声明尺寸 0.5 mm 一致性门禁。当前 CAD 正式评定为 E2：接口感知初步工程
模型（PDR 支撑级），尚非 CDR 详细装配或制造发布模型。
## Phase 33: Evidence-approved product geometry to CAD closure

The common workflow now treats approved product dimensions and installed quantities as physical design inputs rather than report-only metadata. `ProductGeometryAllocationAgent` executes after product assembly and interface-budget reconciliation and before detailed CAD. It supports single products, packed module grids, and distributed units with complete-transaction rollback on missing or invalid rules.

Product geometry creates non-reducible subsystem volume minima. Physical sizing consumes those minima and also enforces a zoned payload-propulsion height floor, so a bus with sufficient aggregate volume but impossible axial packaging cannot pass. The CAD layout layer now selects between a two-column arrangement for large platforms and vertically stacked zones for compact platforms. Both retain explicit wall, payload, thruster, and equipment clearances.

The isolated benchmark uses one optical payload, four 0.5 N thrusters, and five battery modules as `synthetic_fixture / evaluation_only` data. It validates three geometry allocations, exact volume minima, a low-profile battery grid, four complete thruster hardware bodies, deployed and stowed STEP generation, final physics and publication gates, and unchanged hashes for formal mission outputs. The benchmark data remain prohibited from knowledge indexing and real product selection.

Validation completed with the full isolated workflow, 43 quick tests, and the UTF-8 gate. The next dual-track cycle starts from mounting, connector/service keep-out, and thermal-interface allocation; it must preserve the same evidence isolation and cross-mission regression rules.
## Phase 34: Installed product interface and service-space closure

The product chain now continues from verified parameters, assembly quantities, budget minima, and physical envelopes into installed mechanical and thermal interfaces. `ProductInstalledInterfaceAgent` accepts only evidence-approved mounting footprints, service keep-outs, and thermal contact areas. It combines those records with the installed quantity and packing grid and commits all interface allocations atomically.

Detailed CAD checks the mounting footprint against each generated product body, expands the product envelope by its declared service space, verifies bus containment and collisions against other major equipment, and preserves aggregate thermal contact area as a downstream interface allocation. Propulsion units may declare directional containment axes because the nozzle and plume path intentionally leave the primary enclosure; this exception is explicit rather than a disabled containment gate.

The isolated benchmark now carries 30 P0 synthetic parameter records across the optical payload, four-thruster assembly, and five-module battery pack. All three installed-interface allocations, deployed/stowed CAD checks, physics gates, publication gates, and formal-task isolation checks pass. The common workflow remains applicable to Earth observation, lunar observation, planetary observation, and LEO communications; missions without selected products remain `hold` or `not_applicable` without state mutation.

Validation completed with the full isolated workflow, 44 quick tests, and the UTF-8 gate. The next engineering-depth target is route-aware harness and fluid-line allocation plus thermal conductance coupling; the current thermal contact area is an interface floor, not yet a solved contact-resistance model.

## Phase 35: Cross-domain route and thermal-contact closure

The common workflow added atomic electrical-harness, propellant-feed, and mounted thermal-contact transactions. Evidence-approved product values drive ampacity, voltage drop, conductor mass, Reynolds number, Darcy-Weisbach pressure loss, tube mass, bend radius, and contact conductance. CAD resolves route endpoints, creates orthogonal centerlines and supports, and requires actual routed length to remain inside the conservative analytical allocation.

## Phase 36: Product data routing and EMC partitioning

Product routing expanded to high-speed data capacity, lane count, protocol efficiency, cable mass, endpoint connector envelopes, EMC classes, and service-tray separation. CAD creates two connector bodies per point-to-point route and blocks publication when declared power/data separation is not maintained. The isolated benchmark contains four routed networks, eight connector bodies, and three passing EMC pairs without modifying formal mission files.

## Phase 37: Connector pin, loss, and signal-integrity closure

`ElectricalInterfaceIntegrityAgent` now allocates power supply/return/spare pins and data signal/return/shield pins from evidence-approved connector capabilities. It enforces ampacity, return-path ratio, contact voltage drop, `I²R` loss, differential impedance, shielding effectiveness, and termination topology as one rollback-safe transaction. Connector dissipation is coupled into bus power and therefore into time-domain energy and transient thermal analysis.

Detailed CAD reconciles each approved interface with the routed network, two endpoint connector entities, connector envelope, and pin capacity. The isolated benchmark closes two power interfaces and one data interface with `3.431122449 W` connector dissipation; CAD, thermal, operations, physics, final publication, and formal-task SHA-256 isolation all pass. The model remains PDR-support level: explicit netlists, grounding topology, temperature derating, high-frequency insertion/return loss, crosstalk, and measured contact resistance remain release-level work.

## Phase 38: Endpoint netlists, grounding, and hot-case connector derating

The electrical-integrity transaction now requires explicit source and destination pin maps for every selected power and data connector. It validates endpoint presence, `P1...Pn` availability, per-role allocation counts, and assignment uniqueness, then creates one route-scoped netlist record for each allocated pin. Any invalid endpoint or duplicate pin rolls back the same transaction that owns ampacity, voltage drop, contact loss, impedance, and shielding.

Power connector capacity now uses evidence-approved reference temperature and current-derating slope at a declared operating temperature. The isolated payload interface derates each `5 A` pin to `4.625 A`, providing `18.5 A` across four supply/return paths for a `17.857142857 A` route. The battery interface provides `55.5 A` across twelve paths for `42.857142857 A`. Power uses dedicated returns; payload data uses dedicated signal returns, both-end shield termination, and connector-shell-to-chassis bonding.

CAD independently verifies that netlist pins belong to the approved endpoint maps, net IDs are unique, net count equals used pins, two connector entities exist, and their route and envelope remain consistent. The benchmark generates 44 nets and passes CAD, energy, transient thermal, physics, publication, and formal-task isolation gates. Individual 3D contacts, per-net wire sizing, bonding impedance, temperature-dependent contact resistance, and high-frequency insertion/return loss and crosstalk remain future engineering work.

## Phase 39: Per-net wire resistance, thermal loss, and bonding impedance

The harness route model was corrected from a one-way conductor approximation to a complete supply-and-return circuit. Route resistance, voltage drop, conductor mass, and bundle area now include both polarities. This doubles the previously understated route resistance and copper mass without weakening any voltage-drop or mass gate.

Each active supply and return net receives its share of conductor area, current, reference resistance, hot resistance, and `I²R` loss. The parallel net model reconciles to route-level loop resistance and total heating; spare nets retain the declared minimum wire area and zero nominal current. Connector contact resistance and conductor resistance use separate temperature coefficients. The calculated hot contact and wire losses are combined as electrical distribution loss and added to bus power before time-domain energy and thermal verification.

Power and data connectors also require evidence-backed chassis bonding resistance and a maximum allowable value. The isolated benchmark closes `17.658195342 W` wire loss plus `3.636989795 W` connector loss. Bus power rises from `80 W` to `101.295185137 W`, while generation margin remains `246.766 W` and hot-case temperature remains `23.3152 degC`. CAD, physics, publication, and formal-task isolation all pass. Standard wire-gauge selection, insulation and bundle thermal derating, pin-to-pin thermal coupling, and frequency-domain bonding and signal-integrity simulation remain future work.

## Formal stage delivery after Phase 39

The hundred-kilogram-class high-resolution Earth-observation task was regenerated under workflow `v0.33.0` and captured in a versioned delivery directory. The formal solution closes at `285.875 kg`, a `1100 x 900 x 1250 mm` primary bus, two `2x2` branched solar wings, `1250 W` rated array power, `400 Wh` battery capacity, four `0.5 N` chemical thrusters, and `237.310 m/s` available delta-v. Deployed and stowed CAD contain 89 and 91 components and pass all current geometry gates; the equivalent structural first mode is `50.871 Hz`.

The new Chinese overall design report is state-driven and no longer labels itself as workflow `v0.20.0`. It explicitly distinguishes common workflow capability from mission evidence maturity: connector netlists, hot-case wire loss, and bonding gates exist in the common baseline, but this formal mission has no product-level connector evidence and remains `not_applicable` for that transaction. The delivery includes versioned reports and STEP models, full state, verification and evidence products, a manifest, and SHA-256 checksums. DOCX structural and accessibility audits pass; visual page rendering remains unverified because LibreOffice is unavailable and Word rejected background PDF export.
## Phase 40: High-gain telecom antenna physical and CAD closure

The workflow previously accepted a 35 dBi Ka-band link while the formal CAD contained only X-band and S-band patch antennas. `TelecomAntennaAgent` now resolves this inconsistency before structural release. The evaluator uses the classical aperture-gain relation, applies diameter margin and manufacturing increment, calculates focal length, reflector depth and half-power beamwidth, and transactionally rejects pointing, mass-allocation, or launch-protrusion failures.

Detailed CAD now creates a material-specific reflector shell, feed horn, three support members, azimuth and elevation gimbal envelopes, and a mounting bracket. Independent CAD gates reconcile the approved aperture and geometry identity, focal distance, reflector depth, mounting-face fit, stowed protrusion, required entities, low-gain patch clearance, payload and solar-root clearance, and material assignments. Deployed and stowed models use the same approved antenna state.

The formal Earth-observation task selects a 280 mm reflector at 26 GHz for a requested 35 dBi link. The analytical result achieves 35.431 dBi with a 2.883 degree half-power beamwidth, 3.369 kg estimated assembly mass, and 142 mm stowed protrusion. Physics, CAD, and final publication gates pass under workflow `v0.34.0`. The model remains PDR-support level rather than an RF-qualified or manufacturing-release antenna assembly.
## Phase 41: Rate-driven link budget and antenna resizing

The telecom baseline was corrected from a fixed `-160 dBW` receiver threshold and declared spacecraft gain to a rate-driven C/N0 and Eb/N0 contract. The common evaluator accepts explicit information rate, receiver G/T or receive gain plus system noise temperature, required Eb/N0, free-space range, atmospheric, polarization, implementation and other path losses, and required margin. It reports C/N0, achieved Eb/N0, link margin and maximum supported rate.

High-gain antenna sizing now consumes the derived minimum effective transmit gain when the physical contract is complete. Boresight aperture gain is reduced by a deterministic worst-case pointing loss based on normalized HPBW offset; ADCS pointing estimate consistency and effective-gain closure have veto authority. Missions without the physical contract retain the legacy declared-gain path for compatibility and are explicitly marked as such.

For the formal Earth-observation task, the 1200 Mbps contract derives 25.357 dBi required effective spacecraft gain. The smallest margin-rounded solution is a 100 mm reflector, producing 26.458 dBi effective gain, 12.101 dB Eb/N0 and 4.101 dB margin. The deployed and stowed CAD, engineering simulation, physics and publication gates pass under workflow v0.35.0. Receiver assumptions and propagation losses remain stage-design values pending product and availability evidence.
## Phase 42: Structural strength, buckling and mesh-correlation baseline

Structural release expanded from one equivalent yield check and one analytical first mode to independent axial-plus-lateral X/Y launch load cases. The evaluator now calculates axial, bending, shear and von Mises stress, static displacement, yield and ultimate safety factors, local sandwich-panel buckling, global column buckling and orthogonal first modes. Material records carry separate yield, ultimate, compressive and shear allowables and Poisson ratio, while existing joint and detail retention factors remain binding.

The CalculiX global model now executes coarse and refined tetrahedral meshes. Mode, displacement and stress differences must remain inside configured convergence limits, and the refined first mode must correlate with the analytical model. The formal task closes with 50/35 mm mesh sizes, 0.374% mode difference, 0.466% displacement difference and 15.653% stress difference. The refined mesh has 25,250 nodes and 136,026 tetrahedra.

The formal 25 mm equivalent sandwich primary structure is governed by the lateral-Y case. Analytical stress is 12.228 MPa, static displacement is 3.164 mm, local buckling critical stress is 22.846 MPa, and the local buckling safety factor is 2.329. The refined FEM first mode is 39.384 Hz versus 50.871 Hz analytically. The 29.169% difference passes the 30% PDR gate but is close enough that shell panels, equipment masses, decks and joint stiffness are mandatory next-cycle work. The equivalent-solid FEM stress remains non-authoritative for local strength.

## Phase 43: Connected sandwich-shell global FEM

The primary global CalculiX model now uses connected `S4` shell faces, four internal equipment decks, a fixed launch-adapter plane, and four-point distributed subsystem mounting masses. The model distinguishes `2 mm` equivalent load-bearing facesheets from the `25 mm` bus and `20 mm` deck sandwich structural depths. Effective density reconciles the panel share of the structure allocation without treating the full sandwich depth as dense solid material.

The former single-node equipment masses produced artificial local deck modes, high point stress, and excessive displacement. Distributing each assembly mass over four mounting-interface nodes removes this numerical singularity while retaining discrete subsystem mass and location. Publication requires the minimum shell mode to exceed the structural floor and correlates the analytical beam frequency with the closest identified global mode among the first six modes.

The formal Earth-observation shell model closes with 1,040 nodes, 1,114 shell elements, 32 mass elements, zero mass residual, a 29.767 Hz first mode, and a 46.639 Hz fifth global mode. The analytical/global-shell difference is 9.074%. Maximum displacement is 5.863 mm, maximum von Mises stress is 4.622 MPa, and yield safety factor is 8.567. Workflow `v0.37.0` passes engineering simulation, physics, CAD, and final publication gates. Detailed sandwich plies, inserts, fasteners, joint/contact stiffness, random vibration, acoustic response, and ANSYS correlation remain future work.
