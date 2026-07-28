# 知识库状态记录

更新时间：2026-07-21（星载网络、模块化接口、电源接口与深空通信资料补充）

## 当前规模

显式清单 `doc/document_manifest.yaml` 共登记 37 份资料：

- 生产知识文档：31 份
- 非生产资料：6 份，其中 5 份案例/评估资料、1 份待审扫描件
- 文本分块：11,964
- 约束卡：1,220
- 向量：11,964 / 11,964
- 向量模型：`text-embedding-v4`
- 向量维度：1,024

生产分块、约束卡和向量中，隔离案例命中数量均为 0。

## 2026-07-21 新增资料

本轮发现并登记 10 份资料，其中 8 份进入生产知识库：

| 文档 | 主要覆盖领域 | 使用策略 |
|---|---|---|
| Future Satellite System Architectures and Practical Design Issues | 模块化卫星、开放架构、平台—载荷接口 | 方法与约束参考 |
| Mechanical, Thermal, Data and Power Transfer Types for Robotic Space Interfaces | 机械、热、电源和数据多功能接口 | 方法参考 |
| ECSS Power Interface Standard and Handbook overview | 稳压母线、LCL、负载保护和电源接口 | 方法与约束参考 |
| Qualification of One and Two Interconnects in a SpaceWire Link | 线束、连接器、信号完整性和热循环验证 | 方法参考，试验值不得直接泛化 |
| SpaceFibre Network Discovery and Configuration Protocol Development | SpaceFibre/SpaceWire 网络发现、配置和管理 | 方法参考 |
| Standardized SpaceWire Solutions for Next Generation Systems | SpaceWire、SpaceVPX、容错和模块化电子 | 方法参考 |
| NASA Telecommunications Systems Design Techniques Tech Brief | 深空遥测、跟踪、指令和天线设计方法索引 | 方法参考 |
| Design and Verification of High-Speed SpaceWire System | 高速 SpaceWire、FPGA、DMA、路由和验证 | 方法参考，样机指标不得作为通用约束 |

以上资料新增 220 个生产分块。SpaceOps 2025 地面站论文属于具体案例，保持
`evaluation_only`；另有 1 份无法识别题名和来源的扫描 PDF 保持
`review_required`。两者在生产分块、约束卡和向量中的命中数量均为 0。

本轮检索验收覆盖 SpaceWire/SpaceFibre、电源 LCL 接口、模块化开放卫星架构和
深空通信设计，四组查询均正确命中新资料。

## 2026-07-16 新增资料

本轮新增 9 份生产资料：

| 文档 | 主要覆盖领域 | 使用策略 |
|---|---|---|
| NASA Orbital Flight Handbook Volume 1 Part 1 | 轨道力学、轨道传播、任务分析 | 方法与约束参考 |
| Fundamentals of Astrodynamics | 天体力学、轨道传播、摄动 | 方法参考 |
| ECSS-E-ST-35C Propulsion General Requirements | 推进、接口、安全、验证 | 约束证据 |
| NASA Guidelines on Lithium-ion Battery Use in Space Applications | 电池、运行、安全、验证 | 方法与约束参考 |
| CCSDS 502.0-B-3 Orbit Data Messages | 轨道与导航数据交换 | 约束证据 |
| CCSDS 120.1-G-3 Image Data Compression | 图像压缩、星载处理、存储与下行 | 方法参考 |
| CCSDS 120.3-G-1 Spectral Pre-Processing Transform | 多光谱/高光谱预处理与压缩 | 方法参考 |
| CCSDS 133.0-B-2 Space Packet Protocol | 星载数据处理、遥测与分包 | 约束证据 |
| CCSDS 120.0-G-4 Lossless Data Compression | 无损压缩、存储与下行 | 方法参考 |

这些资料均为标准、官方手册、教材或通用方法资料，不包含可直接复制的完整型号设计。

## 地球观测规划补充

本轮新增 3 份地球观测资料，并按自主设计安全边界分类：

| 文档 | 准入状态 | 用途 |
|---|---|---|
| The EnMAP Mission Planning System | 生产方法资料 | 约束驱动排程、功率/存储冲突、云量与耀斑信息、响应式重规划 |
| Resourcesat-1 Data User's Handbook | 隔离案例 | 仅用于评估与对照，不允许复制具体任务、载荷、轨道和地面段参数 |
| Sentinel-3 User Handbook | 隔离案例 | 仅用于评估与对照，不允许复制具体任务、仪器、轨道和地面段参数 |

EnMAP 方法资料贡献 46 个生产分块。Resourcesat-1 和 Sentinel-3 在生产分块、约束卡和向量中的命中数量均为 0。

## 当前知识覆盖

当前知识库已形成以下主要知识面：

- 系统工程、需求分析、验证与技术管理
- CubeSat 机械包络、部署与安全约束
- 质量、功率、电池、热控、姿态控制、通信和推进
- 星务计算机、软件、运行模式和故障处置
- SpaceWire、SpaceFibre、SpaceVPX、星载高速网络和连接器验证
- 模块化开放卫星架构及机械/热/电源/数据多功能接口
- 稳压电源母线、LCL 负载保护与产品电气接口
- 深空遥测、跟踪、指令和地面站接口方法
- 轨道力学、轨道传播、摄动和轨道数据交换
- 载荷图像压缩、光谱预处理、数据分包、存储和下行
- 优化方法、生成式设计、LLM 与 MBSE 方法

新增资料直接支持下一周期的“轨道—可见窗口—任务时序耦合”，尤其补强了轨道传播、图像数据生成、压缩、星载数据处理和电池运行知识。

## 仍需补充

以下知识仍然不足，但不阻塞下一开发周期：

- 月球高精度重力场与长期轨道稳定性模型
- 月球遮挡、太阳照明和地球可见窗口计算方法
- 候选深空地面站坐标、最低仰角、G/T 和可用时段
- 载荷具体成像参数、单次观测时长、原始数据率和允许压缩损失
- 具体电芯的循环寿命、温度降额、允许放电深度和辐照性能
- 真实通信编码调制、协议开销和深空链路可用性参数
- SpaceWire 与 SpaceFibre 的完整现行规范正文和一致性测试要求
- 多主载荷命名空间化质量、功率、热、数据与接口预算方法
- 通用地面段服务接口、调度协议和网络安全约束

## 安全策略

知识库继续采用“约束优先 RAG”：

```text
原始文档 -> 文本抽取 -> 生产分块 -> 约束卡 -> Agent 设计推理
                                            -> 工程计算与验证
```

- 标准和官方指南用于形成约束与验证依据。
- 教材和方法报告用于建立计算方法，不直接提供型号答案。
- 完整设计案例保持 `evaluation_only`，不得进入生产索引。
- 所有新增文档必须先登记显式清单，再在 staging 中构建和验证。
- staging 通过数量、维度、编码和隔离门禁后，才允许原子提升。

## 常用检查

```powershell
F:\conda\envs\cubesat_env\python.exe tests\test_document_ingestion.py
F:\conda\envs\cubesat_env\python.exe scripts\check_text_encoding.py
F:\conda\envs\cubesat_env\python.exe rag\hybrid_retriever.py "lunar orbit image compression battery operations constraints"
```
