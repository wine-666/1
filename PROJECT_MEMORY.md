# 项目持久记忆与重开交接

## Latest organization increment: categorized validation suite

- All 69 deterministic Python test programs were moved from the flat `tests/` directory into `workflow`, `agents`, `gates`, `integration`, `engineering`, `missions`, `validation`, and `knowledge` responsibility folders.
- Every moved script now resolves the project root through `Path(__file__).resolve().parents[2]`; direct execution remains supported from the project root with Python 3.11.
- `scripts/validation/run_tests.py` retains explicit ordered test paths for `quick`, `core`, and `full`. It does not depend on filesystem enumeration order.
- The migration-mode exclusions now reference the categorized post-freeze and final-acceptance paths. Engineering, physics, evidence, robustness, CAD, and mission checks remain mandatory.
- `tests/README.md` documents category ownership, direct execution expectations, stable unified commands, and the restricted meaning of `--allow-pending-rebaseline`.
- A shared hybrid-payload mission fixture was extracted to `tests/support` so categorized tests do not import each other by bare filename.
- Two stale test inputs were corrected without weakening gates: the architecture-safety valid patch now changes solar power from the `100 W` baseline to `110 W`, and the successful natural-language workflow test uses the physically closed 6U lunar-observation baseline instead of demanding publication of a 12U Earth-observation case that the stowed-array gate correctly blocks.
- All 68 migration-mode full-profile entries pass in `684.3 s`. This covers every categorized test except the two strict post-rebaseline checks and includes the UTF-8/ASCII gate; strict zero-drift and final acceptance remain intentionally deferred.
- The frozen regression runner remains intentionally drifted pending the consolidated `v0.48.0` change request and explicit rebaseline.
- Next organization step after validation: add a configuration-ID registry, then package READMEs and a unified CLI before the final controlled v0.48 validation/rebaseline cycle.

## Previous organization increment: spacecraft CAD split

- The former `spacecraft_design/engineering/spacecraft_cad.py` contained 2,467 lines and 108,334 bytes in one class with a 2,322-line `build()` method.
- CAD is now layered into `cad_geometry.py` for form-factor rules, component envelopes, route centerlines, supports, connectors, and material assignment; `cad_validation.py` for STEP, optical, solar-array, and containment gates; `cad_assembly.py` for subsystem construction and publication state; and a 12-line `spacecraft_cad.py` compatibility facade.
- Both public v0.47 symbols, `DetailedSpacecraftCadBuilder` and `form_factor_dimensions_mm`, remain available at the original import path.
- Targeted Python 3.11 validation passes for architecture dependencies, detailed 6U/12U and communications CAD, large reflector geometry, deployed/stowed publication, physical sizing, platform resizing, propulsion nozzle geometry, and material modeling.
- All 54 migration-mode quick regressions pass in `110.1 s`, the UTF-8/ASCII gate passes, and the end-to-end smoke workflow publishes the split CAD path successfully.
- Geometry equations, component names, material assignments, route envelopes, mass-property inputs, propulsion dimensions, antenna dimensions, solar-array topology, clearance thresholds, and STEP publication gates were not weakened or changed.
- `cad_assembly.py` intentionally retains the mission-independent subsystem construction sequence as one implementation unit in this cycle. Further subsystem-factory extraction is optional CAD maintainability work and is not required before workflow convergence.
- The frozen `spacecraft_cad_interface` remains intentionally drifted pending the consolidated `v0.48.0` change request and explicit rebaseline.
- Next organization step after complete regression: categorize tests by workflow, Agents, gates, integration, engineering, missions, validation, and knowledge while preserving the unified runner command.

## Previous organization increment: engineering simulation split

- The former `spacecraft_design/engineering/engineering_simulation.py` monolith contained 2,520 lines and 108,144 bytes across backend discovery, GMAT execution, SciPy orbit propagation, analytical structural screening, joint screening, Gmsh/CalculiX FEM generation, solver execution, result parsing, and top-level orchestration.
- It is now divided into `simulation_backends.py` for backend discovery and orbit cross-checking, `structural_screening.py` for equivalent-structure and joint physics, `structural_fem.py` for meshing/solver decks/result parsing, and a 52-line `engineering_simulation.py` compatibility orchestrator.
- All seven public evaluator classes exposed by the v0.47 baseline remain importable from `engineering_simulation.py`.
- Targeted Python 3.11 validation passes for architecture dependencies, celestial environment/GMAT integration, complete engineering simulation, material modeling, and dual-track isolation.
- All 54 migration-mode quick regressions pass in `116.3 s`, the UTF-8/ASCII gate passes, and the end-to-end smoke workflow passes through the split simulation facade.
- No loads, material properties, factors of safety, modal thresholds, buckling equations, joint assumptions, mesh-convergence rules, solver commands, correlation criteria, or backend evidence semantics were changed.
- The frozen `engineering_simulation_interface` remains intentionally drifted pending the consolidated `v0.48.0` change request and explicit rebaseline.
- Next organization step after complete regression: split `spacecraft_design/engineering/spacecraft_cad.py` into geometry primitives, subsystem assembly, and publication orchestration.

## Previous organization increment: multi-Agent module split

- The former `spacecraft_design/agents/multi_agent.py` monolith contained 2,046 lines and 92,551 bytes across context contracts, specialist adapters, release assessment, report rendering, registry construction, orchestration, operations transport, and output persistence.
- It is now divided into `agent_context.py` for stable context and helper contracts, `workflow_agents.py` for reusable specialist adapters, `release_agents.py` for verification/convergence/report rendering, and `multi_agent.py` as the compatibility facade, registry, recovery coordinator, and workflow runner.
- The compatibility facade retains all 57 public classes and functions exposed by the v0.47 baseline. Existing imports of `WorkflowRunner`, `MissionDesignInput`, `AgentContext`, `EphemerisSourceResolver`, and mission-run helper functions remain valid.
- Monkeypatch-compatible integration points used by deterministic tests remain in the facade for knowledge retrieval, ephemeris discovery, and robustness-recovery transaction injection.
- Targeted Python 3.11 tests pass for architecture dependencies, ephemeris sources, robustness recovery rollback, capability composition, and operations events.
- All 54 migration-mode quick regressions pass in `153.2 s`. The encoding gate was updated to recognize `release_agents.py` as the user-output boundary and now correctly requires the context, workflow-Agent, and compatibility-facade modules to remain ASCII-only; the UTF-8/ASCII gate passes.
- The end-to-end smoke workflow also passes after exercising the split registry, all active Agent adapters, physical and verification gates, CAD generation, state persistence, trace generation, and Markdown report rendering.
- No engineering equations, workflow ordering, Agent IDs, dependency declarations, state keys, gate thresholds, or publication decisions were changed.
- The frozen `multi_agent_workflow_interface` remains intentionally drifted pending the final batched `v0.48.0` change request, cross-family validation, and explicit rebaseline.
- Next organization step after validation: split `spacecraft_design/engineering/engineering_simulation.py` by backend, structural analysis, and orchestration responsibilities.

## Previous organization increment: architecture dependency gate

- The v0.47 categorized baseline is preserved at Git commit `432d648` and tag `v0.47.0-layout-baseline`.
- `ArchitectureDependencyValidator` performs deterministic AST inspection of every reusable Python source file and the root CLI entry.
- The gate blocks production dependencies on `scripts`, `tasks`, or `tests`; `engineering` dependencies on `missions`; task-instance module imports; and legacy flat-root imports.
- Capability routing now lives in `spacecraft_design/workflow/capability_routing.py`. `spacecraft_design/missions/mission_routing.py` remains a compatibility export so external callers retain the established API while engineering models no longer depend on mission composition.
- The dedicated architecture test includes synthetic fault injection for reverse dependencies, engineering-to-mission coupling, task-specific imports, and legacy root imports.
- Targeted Python 3.11 validation passes for the architecture gate, mission capability routing, and observation performance. The current production tree contains 72 Python files and zero dependency violations.
- All 54 migration-mode quick regressions pass in `111.0 s`, and the UTF-8 gate passes. Zero-drift and project-final-acceptance tests were intentionally excluded because the batched `v0.48.0` rebaseline is not yet authorized by completed validation evidence.
- `scripts/validation/run_tests.py` now registers the architecture gate in the quick profile. This file and the other touched frozen interfaces remain part of the planned batched `v0.48.0` controlled transition; do not claim zero frozen drift or release acceptance until the remaining organization work, exact change request, full validation, and explicit rebaseline are complete.
- Next organization step: split `spacecraft_design/agents/multi_agent.py` without changing workflow ordering, state transfer, physics gates, evidence gates, or accepted mission behavior.

## Latest formal stage product: large Earth-observation v0.39 delivery

- The current formal snapshot is `tasks/large_earth_observation_stage_test/deliverables/v0.39.0_2026-07-27`. It adds PDR local joint screening to the v0.38 connected-shell global model and retains the deployed/stowed CAD, Chinese report, core state, evidence, visual QA, and verified checksums.
- `StructuralJointEvaluator` distributes subsystem and deck self-mass to four internal decks and evaluates axial separation, lateral shear, and equipment-CG overturning moment in X and Y. It gates bolt yield/ultimate combined stress, bracket bearing, edge tear-out, facesheet pull-through, potted-insert core shear/tension, friction slip, joint separation, and joint-hardware mass closure.
- The formal design uses 16 M5-class conceptual fasteners per deck, 8,000 N nominal preload, 0.75 retained-preload factor, 0.20 interface friction coefficient, and 45 mm potted inserts. These are explicit PDR assumptions pending supplier evidence and joint testing, not selected flight hardware.
- Deck 4 is governing with `129.34545 kg` supported mass. The governing case is `deck_4_lateral_x`; friction slip controls at safety factor `1.513664` against a `1.5` requirement. Do not weaken or hide this narrow margin. The next structural cycle should improve the design through interface topology, preload robustness, fastener count/placement, or tested friction data.
- Estimated joint hardware mass is `3.394087 kg`, allocated inside the `72.44 kg` structure budget without double counting. Regression tests reject low preload and joint hardware that exceeds the structure allocation.
- Global v0.38 structural results remain stable: nominal/softened first modes `27.19152/25.26279 Hz`, global-correlated mode `51.23335 Hz`, analytical difference `0.706782%`, maximum displacement `6.701300949 mm`, maximum stress `4.618948775 MPa`, and yield safety factor `8.573379`.
- Formal workflow, final verification, physics, engineering simulation, engineering tests, dual-track isolation, smoke workflow, text encoding, 16-page visual QA, accessibility audit, and 38-file checksum audit all pass.

## Previous formal stage product: large Earth-observation v0.38 delivery

- The current formal snapshot is `tasks/large_earth_observation_stage_test/deliverables/v0.38.0_2026-07-27`. It contains the Chinese report in Markdown, DOCX, and PDF, deployed and stowed STEP assemblies, core state and evidence files, 16 final page renders, an accessibility audit, a delivery manifest, and verified SHA-256 checksums.
- Workflow `0.38.0` replaces ideal shared deck/sidewall nodes with inset internal decks and 176 distributed CalculiX `B31` equivalent deck-edge connector beams. The formal model uses a 25 mm deck inset, a 20 x 8 mm equivalent connector section, and a 71.7 GPa nominal modulus.
- The nominal connected-shell first mode is `27.19152 Hz`. The 50%-stiffness joint case remains above the unchanged `25 Hz` physical gate at `25.26279 Hz`; the mode drop is `7.093131%` against a `30%` maximum.
- The correlated global mode is mode 6 at `51.23335 Hz`, within `0.706782%` of the `50.871242 Hz` analytical result. Maximum displacement is `6.701300949 mm`, maximum von Mises stress is `4.618948775 MPa`, yield safety factor is `8.573379`, and mass residual is approximately zero.
- Connector-equivalent thickness screening rejected 3, 5, and 6 mm because the softened case did not satisfy the 25 Hz gate. The final 8 mm value passed without weakening any structural threshold.
- This remains a PDR-support global model, not CDR, qualification, manufacturing, or flight-release authority. Sandwich ply details, inserts, fasteners, preload, nonlinear contacts, deployable-joint flexibility, harness details, release internals, workmanship variability, ANSYS cross-validation, and hardware correlation remain open.
- Final validation passed: `test_engineering_simulation.py`, `test_dual_track_baseline.py`, `smoke_workflow.py`, and `check_text_encoding.py`. The default lunar smoke profile now declares mass minimization as a soft objective after physical and verification closure, satisfying the mission-contract gate without adding a new hard mass or volume limit.

## Previous formal stage product: large Earth-observation v0.37 delivery

- The current formal large Earth-observation snapshot is under `tasks/large_earth_observation_stage_test/deliverables/v0.37.0_2026-07-27` and must not be confused with the isolated synthetic product-integration benchmark.
- The formal task closes at `285.875 kg` with a `1100 x 900 x 1250 mm` bus, `2x2` branched arrays on each side, `1250 W` rated solar power, `400 Wh` battery capacity, four `0.5 N` chemical thrusters, and `237.310 m/s` available delta-v.
- Deployed and stowed CAD contain 97 and 99 components respectively. Both STEP snapshots and final CAD gates pass. The connected-shell CalculiX first mode is `29.767 Hz`; the correlated global shell mode is `46.639 Hz`, within `9.074%` of the `50.871 Hz` analytical global mode. This remains PDR-support fidelity, not CDR or manufacturing authority.
- The detailed report is `large_earth_observation_detailed_design_report_v037_zh.docx`; the delivery directory also retains its 16-page PDF, Markdown source, full design state, verification matrix, product-evidence assessment, execution result, manifest, and SHA-256 checksums.
- The formal mission does not yet declare product-level connector pin, wire, contact, or bonding evidence. Its electrical-integrity state is correctly `not_applicable`; do not copy synthetic benchmark connector values into it.
- Document accessibility audit reports zero findings. LibreOffice `26.2.5.2` is available at `F:\program\env\LibreOffice\app\program\soffice.com`; its cache and profiles must remain under `F:\program\env\LibreOffice`. All 16 rendered report pages were inspected successfully.

## Latest baseline: workflow v0.33.0 per-net wire and bonding physics

- Electrical route resistance and conductor mass now represent the complete supply-and-return loop. Do not revert to a single one-way conductor when calculating voltage drop, mass, or heat.
- Each power net includes current, conductor area, reference resistance, hot resistance, and wire loss. Active parallel nets reconcile to route-level loop resistance; spare nets retain a declared minimum conductor area with zero nominal current.
- Connector contact resistance and copper wire resistance use separate evidence-backed temperature coefficients and reference temperatures. Hot values, not room-temperature values, drive voltage drop and `I²R` dissipation.
- Evidence-backed chassis bonding resistance is a release gate for both power and data connectors. It is checked separately from dedicated electrical return and signal-reference topology.
- `electrical_distribution_loss_w = connector_loss_w + wire_loss_w` is added to bus power and therefore reaches operational energy and transient thermal models.
- The isolated benchmark adds `21.295185137 W` distribution loss to the original `80 W` bus load while preserving positive power and thermal margins and unchanged formal-task hashes.
- Remaining depth: standard wire-gauge catalogue selection, insulation thermal limits, bundle current derating, connector pin thermal interaction, frequency-dependent bonding impedance, insertion/return loss, and crosstalk simulation.
- Latest validation passed: complete isolated workflow, dedicated routing/electrical/CAD tests, dual-track isolation, all 46 quick tests, and the UTF-8 gate.

## Latest baseline: workflow v0.32.0 endpoint netlists and hot-case ampacity

- Electrical-interface rules now contain explicit source and destination pin maps. `ElectricalInterfaceIntegrityAgent` validates `P1...Pn` availability and uniqueness and emits a route-scoped endpoint netlist for every allocated supply, return, spare, signal, and shield pin.
- Power capacity uses `I_pin,derated = I_pin,rated * max(0, 1 - max(0, T_operating - T_reference) * derating_percent_per_c / 100)`. The full connector transaction rolls back when hot-case capacity is below route current.
- Power grounding, data signal return, shield termination, and shield-to-chassis bonding are explicit topology gates rather than descriptive text.
- CAD verifies net count, endpoint pin membership, connector entity count, connector envelope, route ID, and approved pin capacity. It does not yet create individual 3D contact solids.
- The isolated benchmark produces 10 payload-power nets, 28 battery-power nets, and 6 payload-data nets. Both power routes use a `0.925` derating factor at `40 degC` and retain positive current-capacity margin.
- Remaining engineering depth: net class and wire-gauge assignment per pin, chassis bonding impedance, temperature-dependent contact resistance, insertion/return loss, crosstalk, connector 3D contact geometry, and measured qualification evidence.
- Latest validation passed: the complete isolated workflow, dedicated electrical/CAD tests, dual-track isolation, all 46 quick tests, and the UTF-8 gate.

## Latest baseline: workflow v0.31.0 connector electrical integrity

- `ElectricalInterfaceIntegrityAgent` closes connector pin allocation, supply/return current capacity, contact voltage drop, `I²R` loss, differential impedance, shielding effectiveness, and shield termination after route generation.
- The transaction is atomic. Any missing evidence, inadequate ampacity, excessive voltage drop, insufficient return pins, impedance violation, or shielding violation rolls back all electrical-interface effects.
- Committed connector loss is added to bus power before CAD, transient thermal, operations, physics, and final verification execute.
- CAD requires each approved electrical route to have the same route ID, two endpoint connector entities, an envelope no smaller than the declared route envelope, and used pins not exceeding approved capacity.
- The isolated benchmark has two passing power connectors and one passing data connector. Total connector loss is `3.431122449 W`; formal mission fingerprints remain unchanged.
- Remaining engineering depth: explicit netlist and pin map, grounding topology, temperature-dependent derating, insertion/return loss, crosstalk simulation, and measured contact-resistance evidence.
- Latest validation passed: the complete isolated workflow, dedicated electrical/routing/CAD tests, dual-track isolation, quick regression, and the UTF-8 gate.

## Latest baseline: workflow v0.30.0 data harness and EMC partitioning

- Product routing now includes power, high-speed data, propellant, and thermal-contact networks in one evidence-gated transaction.
- Data routes require evidence-backed payload rate and connector lane rate, plus explicit lane count, protocol efficiency, route mass, bend radius, endpoints, connector envelope, support spacing, EMC class, and tray lane allocation.
- CAD creates two connector envelopes per point-to-point route and performs pairwise EMC separation checks between power and data classes. The isolated benchmark has four routes, eight connector entities, and three passing EMC pairs.
- The benchmark data route provides `900 Mbps` effective capacity for `800 Mbps` demand. These are synthetic software-test values, not a selected flight interface.
- Remaining release-level work includes connector pin assignment, return-current paths, shielding termination, impedance discontinuity, crosstalk/EMI numerical analysis, rounded bend solids, and clamp fastener details.
- Latest validation passed: complete isolated workflow, dual-track isolation, detailed CAD, all 45 quick tests, and the UTF-8 gate.

## Latest baseline: workflow v0.29.0 endpoint-resolved routing

- Cross-domain routes now declare real source and destination components, an orthogonal routing strategy, connector count, maximum support spacing, and a conservative analysis length.
- CAD resolves component centers after packing, generates route centerline segments and support locations, and blocks publication if actual centerline length exceeds the length used for electrical or fluid calculations.
- The benchmark CAD contains one connected tank-to-valve-manifold route and two service-tray electrical routes. Route entities use distinct harness, titanium-tube, and support materials rather than the primary-structure material.
- Thermal contacts now report both conductance and resistance and must satisfy an explicit maximum resistance. Detailed connector geometry, rounded tube bends, clamp fasteners, EMC separation classes, and measured contact resistance remain future work.
- All synthetic routing data remains `evaluation_only`, is not indexed, and is isolated from formal Earth-observation, lunar, and communications tasks.
- Latest validation passed: complete isolated workflow, dedicated routing and CAD tests, dual-track isolation, all 45 quick tests, and the UTF-8 gate.

## Latest baseline: workflow v0.28.0 cross-domain routing

- The common, mission-independent workflow includes `CrossDomainRoutingAgent` after `ProductInstalledInterfaceAgent` and before CAD.
- The routing transaction computes electrical ampacity, conductor area, resistance, voltage drop and harness mass; propellant Reynolds number, Darcy-Weisbach pressure loss, outlet-pressure margin and tube mass; bend-radius margins; and thermal-contact conductance.
- Product parameters must originate from approved P0-P3 evidence. Route geometry and screening material assumptions must carry explicit source IDs. Any missing source or physical-gate failure rolls back the full transaction.
- Thermal contact uses `G_contact = h_contact * A_contact` and adds product conductance to the existing six-node thermal network. It does not replace baseline bus conductance.
- CAD remains an interface-aware PDR-support envelope model. It now gates route-corridor availability and route component presence, but connector pin geometry, detailed clamp locations, EMC analysis, valve internals, measured contact resistance, and manufacturing drawings remain future release-level work.
- The isolated `verified_product_integration_benchmark` contains only `synthetic_fixture / evaluation_only` route data and cannot enter the knowledge index. Its formal large-Earth-observation fingerprints remain unchanged.
- Latest validation passed: configuration evaluation, capability routing, routing transaction tests, transient thermal tests, the complete isolated benchmark including final publication gates, all 45 quick tests, and the UTF-8 gate.

更新时间：2026-07-23

## 1. 给新会话或新 Agent 的指令

你正在继续开发一个通用智能自主卫星设计系统，而不是一个只设计 6U 月球立方星的项目。
在修改代码前：

1. 阅读本文件。
2. 阅读 `doc/framework/development_history.md`。
3. 阅读 `doc/framework/project_structure.md`。
4. 阅读适用于改动目录的说明文件。
5. 运行最小相关测试，再运行 `scripts/validation/run_tests.py quick`。
6. 完成实质性修改后更新 `CHANGELOG.md`；若当前状态、硬性原则、限制或下一步发生变化，
   同时更新本文件。

所有 Python 命令必须使用：

```text
F:\conda\envs\cubesat_env\python.exe
```

不要使用 Codex 自带 Python、系统 Python 或其他 Conda 环境替代项目 Python 3.11。

## 2. 项目目标

最终目标是让用户输入任务需求后，系统能够自主完成：

1. 需求解析和冲突识别。
2. 任务族、中心天体和能力组合路由。
3. 专业 Agent 自组织参与和共享状态传递。
4. 架构候选生成与安全边界过滤。
5. 质量、功率、数据、通信、推进、热控、姿态和结构联合闭环。
6. 轨道、任务时序和长期机会规划。
7. 物理守恒 Agent 实时否决不可能方案。
8. 生成可追踪的设计状态、初步工程报告和 STEP 模型。
9. 在最终发布阶段调用高保真仿真后端交叉验证。

系统必须自主完成设计推理，不能照抄案例中的现成型号、设备清单或总体布局。

## 3. 不可违背的设计原则

### 3.1 通用性

- 月球观测、地球观测和 LEO 通信只是回归场景。
- 不允许把工作流写死为地月任务、CubeSat 或 Starlink 类任务。
- 任务需求决定中心天体、载荷模型、轨道环境、参与 Agent 和验证规则。
- 新平台默认按任务能力、功率、热控、推进和物理包络反推尺寸。

### 3.2 约束策略

- 质量与体积只有在用户明确给出时才是硬门禁。
- 未指定上限时，湿质量是优化目标，不是固定上限。
- 不恢复早期的分系统 `3 kg` 上限、太阳翼 `180 W` 上限或电池 `220 Wh` 上限。
- 不使用“所有分系统统一减少 5%”一类没有物理依据的减重策略。
- 物理规律、能量守恒、材料特性、热平衡和数据守恒优先于外形紧凑。

### 3.3 知识安全

- 生产知识由 `doc/document_manifest.yaml` 显式准入。
- 完整型号设计报告和案例只允许 `evaluation_only`。
- `production_allowed: false` 和 `case_copy_risk: true` 的资料不得进入生产分块或向量。
- 新资料先构建 staging，验收后再提升正式索引。
- 不能把方法论文中的单一试验数值当成通用硬约束。

### 3.4 代码与编码

- 内部代码、配置键和 Agent 契约优先使用 ASCII English。
- 中文用于用户输入、用户输出和知识文档。
- PowerShell 读取中文时必须显式使用 UTF-8。
- 修改应解决根因，避免复制旧版本文件或增加平行实现。

## 4. 当前系统架构

### 4.1 工作流入口

- `main.py`：OpenAI-compatible 顶层 Agent 入口。
- `user_mission_design.py`：自然语言需求编译并运行设计。
- `multi_agent.py`：配置驱动的工作流、共享状态和输出保存。
- `configs/workflow.yaml`：执行顺序和依赖。

### 4.2 需求与任务路由

- `requirements_engine.py`：解析任务族、轨道、寿命、平台和附加能力。
- `mission_routing.py`：解析任务族、中心天体、性能模型和 active Agents。
- `configs/mission_families.yaml`：任务族与能力契约。
- `celestial_environment.py` 和 `configs/celestial_bodies.yaml`：统一天体物理参数。

当前已登记 Earth、Moon 和 Mars。Mars 只有物理常数和 GMAT 映射，尚未开放完整任务族，
因为火星大气、辐射、热环境、通信和高精度轨道模型还不完整。

### 4.3 多 Agent 与实时反馈

- `CapabilityRouterAgent` 生成可审计执行计划。
- `CapabilityResourceArbitrationAgent` 在昂贵计算前检查姿态和共享资源冲突。
- `SpecialistNegotiationController` 使用共享设计总线进行多轮提案、接受、拒绝和重新计算。
- `PhysicsConstraintAgent` 对质量、能量、数据、热、推进和动力学拥有否决权。
- 不需要的 Agent 产生 `not_applicable` 状态，而不是静默消失。

### 4.4 物理与工程模型

- `physical_sizing.py`：按密度、功率密度、包装率、太阳翼和电池反推平台尺寸。
- `communications_capacity.py`：多波束通信容量驱动功率、质量、散热和太阳翼。
- `propulsion_transient.py`：火箭方程、质量流率、燃烧时间、机动窗口和事件能量。
- `material_model.py`：材料密度、弹性模量、强度和等效刚度。
- `transient_thermal.py`：多节点瞬态热模型。
- `attitude_payload_dynamics.py`：模式切换、轮系容量、稳定时间和动态抖动。
- `solar_power_coupling.py`：姿态、照明和太阳翼跟踪耦合。
- `physics_constraints.py`：跨域守恒和物理否决。

### 4.5 仿真后端

配置见 `configs/simulation.yaml`：

- 轨道基线：SciPy 两体传播。
- 轨道外部后端：GMAT，位于 `F:/program/env/GMAT`。
- 结构基线：等效梁/壳筛选。
- 结构外部后端：Gmsh + CalculiX，CalculiX 由 PrePoMax 安装提供。
- ANSYS 2024 R2 已登记但默认关闭，只用于最终热/结构交叉验证。
- 所有运行缓存、日志和临时文件应写入 F 盘配置目录，不占用 C 盘。

## 5. 当前知识库状态

截至 2026-07-21：

- 清单登记：37 份。
- 生产文档：31 份。
- 非生产资料：6 份。
- 正式分块：11,964。
- 正式约束卡：1,220。
- 正式向量：11,964，维度 1,024。
- embedding 模型：`text-embedding-v4`。
- 正式向量文件约 291 MB。

最新补充覆盖 SpaceWire、SpaceFibre、SpaceVPX、模块化开放卫星接口、电源 LCL 和深空通信。
`SpaceOps2025_0311.pdf` 保持案例隔离；`A793AE...attachment.pdf` 因无法识别来源保持待审。

Python 3.11 环境缺少 AES PDF 的 `cryptography` 依赖。`rag/extract_docs.py` 只对 5 份既有
CCSDS 加密 PDF 使用已验证的 `doc/extracted` 文本回退；无可信缓存时必须失败，不能静默跳过。

## 6. 当前验证状态

最近已验证：

- 快速回归：24 项通过。
- 标准月球完整工作流通过。
- LEO 通信完整工作流通过。
- 地球观测 + 通信中继混合任务通过。
- 地球观测 + 可扩展多波束通信双主载荷完整工作流通过。
- 12U 月球多光谱观测阶段任务已生成中文详细报告和 28 实体 STEP；主舱体为
  `200 x 200 x 300 mm`，完整 STEP 为太阳翼展开构型，不代表发射收拢包络已验证。
- 能力冲突能够在详细设计前即时否决。
- 知识库配置、文档准入、知识推理、RAG 缓存和编码检查通过。

常用验证命令见 `README.md`。完整回归可能较慢，优先先跑修改相关测试。

## 7. 当前明确边界

### 7.1 多主载荷当前能力与边界

现在支持“多个主要载荷模型 + 多个辅助能力”。每个主要载荷必须在
`budgets.payloads.<model_name>` 下拥有显式命名空间；`PayloadPortfolioEvaluator` 分别求值并
聚合质量、功率、废热、数据率、通信配置、散热器面积和太阳翼需求。`budgets.payload` 保留为
主载荷可编辑兼容接口，单载荷任务行为不变。缺少任一命名空间时，路由器会明确拒绝任务，
避免状态覆盖。

已通过的组合回归是 `optical_imaging + scalable_multibeam_communications`。这证明工作流支持
双主载荷联合物理闭环，但不代表任意新载荷模型无需注册即可自动组合。多载荷任务现在还必须
提供 `budgets.payload_interfaces`，逐载荷检查安装面积与固有频率、供电线束质量与损耗、原始数据
通道容量、EMC 裕量和必须同时运行的组合，并输出独立证据路径。线束质量、损耗和废热进入组合
预算。当前证据仍属于概念/初步工程级，尚未替代详细支架有限元、线束路由、连接器针脚、EMC
分析和环境试验。

多载荷任务还使用 `operations.payload_mode_matrix`。每个主要载荷拥有独立模式、姿态目标、实际
功率、废热、压缩/原始数据率和稳定性门禁。机会调度、姿态动力学、瞬态热与时间域能量/数据守恒
使用同一解析矩阵。必须同时运行的组合只有在接口允许且姿态目标兼容或显式给出共同姿态时才能
通过；否则发布门禁拒绝。

### 7.2 工程成熟度

- 当前结果属于概念设计和初步工程筛选，不是飞行认证结果。
- GMAT 当前主要做点质量轨道交叉检查。
- CalculiX 当前用于结构筛选，不包含完整连接、预紧、线束和释放机构细节。
- CAD 是接口感知包络模型，不是制造级装配模型。
- ANSYS 尚未纳入日常自动闭环。

### 7.3 知识缺口

- 月球高精度重力场、长期稳定性和真实遮挡/照明。
- 深空地面站 G/T、可用时段、编码调制和服务约束。
- SpaceWire/SpaceFibre 完整现行规范正文与一致性测试。
- 具体电芯、推进器、天线和载荷的可采购工程数据。
- 可验证的连接器/线束路由、EMC 分析、支架有限元和环境试验证据。

## 8. 历史上已删除或禁止恢复的错误假设

- 12U 固定为细长 `10 x 10 x 120 cm` 的错误几何理解。
- 平台必须限制为 12U 或小型 CubeSat 的默认约束。
- 所有部件使用同一种金属材料导致一阶频率虚高。
- 推进系统使用与平台质量无关的固定小体积和固定推进剂。
- 通信载荷只按单信道速率、不按波束数量和聚合容量扩展。
- 热控 Agent 把需要增大的散热器反向压回 `0.6 m2`。
- 推进轴永远固定在几何原点而不允许对准质心。
- 任务类型之间互斥，导致“地球观测 + 通信中继”被错误拒绝。

## 9. 重开任务时的推荐提示词

可以把下面内容发给新会话：

```text
请读取 F:\cubeset\cubesat_mvp\PROJECT_MEMORY.md、README.md、
doc\framework\development_history.md 和 doc\framework\project_structure.md，
继承当前通用智能自主卫星设计项目。所有 Python 命令使用
F:\conda\envs\cubesat_env\python.exe。先检查当前文件和测试状态，
不要恢复历史质量/体积上限，不要把项目单一化为 CubeSat、月球或 LEO 通信任务。
继续 PROJECT_MEMORY.md 中记录的下一开发周期。
```

## 10. 仓库与备份提醒

`F:\cubeset\.git` 当前不是有效 Git 工作树。不能依赖 `git status`、提交历史或回滚。
在用户初始化 Git 之前，重大重构应先建立明确的文件级备份或输出清单。

## 11. 强制变更记录规则

从 2026-07-21 起，所有实质性开发必须记录到项目根目录 `CHANGELOG.md`。开发周期未更新
变更记录时，不应视为完成。里程碑级架构变化还应同步追加到
`doc/framework/development_history.md`，确保新会话不仅知道“改了什么”，也知道“为什么改”。

## 12. 最新阶段测试：百公斤级对地观测

已完成 `large_earth_observation_stage_test`：

- 任务为 550 km SSO 高分辨率多光谱对地观测；“类似星链”只表示数百公斤级平台尺度，
  不表示复制星链通信载荷或总体设计。
- 当前闭环质量 `344.822 kg`，主舱体 `1150 x 950 x 1350 mm`，无固定质量或体积上限。
- 载荷达到 `1.0 m` GSD、`8.192 km` 幅宽、`112.865` SNR；质量 `72.723 kg`、
  功率 `404.390 W`、压缩数据率 `434.959 Mbps`。
- 中文报告：`tasks/large_earth_observation_stage_test/docs/large_earth_observation_detailed_design_report_zh.md`；
  Word 报告为同目录同名 `.docx`。
- STEP：`tasks/large_earth_observation_stage_test/outputs/cad/large_earth_observation_stage_design.step`，
  共 28 个实体；450 mm 光学口径由 462 mm 遮光筒外包络覆盖。
- 混合材料解析一阶模态 `44.594 Hz`，CalculiX 质量等效连接主舱一阶模态 `34.937 Hz`。
  后者仍未建模接触、紧固件、铰链、释放机构、预紧和接头刚度，不是飞行鉴定值。
- 当前展开包围盒约 `33178 x 1007 x 2474 mm`。16 m2 总有效太阳翼面积没有双计，
  但双侧窄长翼导致跨度过长，后续 CAD 应改为多折叠板并验证发射收拢包络。
- 光学载荷产品、光机铺层、合格电池、5 N 级推进产品和航电组件仍为开放选型。

## 13. 最新工作流能力：长期任务约束优化

工作流版本已更新为 `0.8.0`。最终长期规划不再只使用优先级贪心，而是由
`schedule_optimization.py` 使用 SciPy MILP/HiGHS 最大化任务价值并约束：

- 强制任务、唯一选择、最早开始时间和截止期。
- 活动互斥与不同姿态目标的最小转换时间。
- 增量能量预算、时序存储容量、下行能力和边界数据积压。
- 任务明确给出的模式热运行时长；未给出时不虚构通用热限制。

求解后必须执行分钟级资源回放。`long_horizon.optimization.post_solve_status` 检查强制任务、
最低电池 SOC、未满足负载、存储溢出和边界积压；最终发布规则会拒绝回放失败的优化计划。
求解器失败或模型不可行时会记录原因并显式回退到旧贪心算法，不允许静默降级。

设计空间内部迭代仍使用快速筛选，只有最终 LongHorizon Agent 运行 MILP，防止每个候选方案
重复求解。Earth 和 Moon 7 天回归、25 项快速测试和端到端烟雾工作流均通过。

推荐下一周期：建立 Agent 状态依赖图、变更传播和增量重算缓存，使一个分系统参数改变后只重算
受影响的 Agent 和验证规则，而不是重新执行完整工作流。

## 14. 最新工作流能力：安全增量执行

工作流版本最初在该阶段为 `0.9.0`；当前已升级至 `0.10.0`。`WorkflowRunner.run(incremental=True)` 会读取同一任务目录中的
`design_state.json` 和 `execution_cache.json`，比较任务配置并只重算受影响步骤。默认
`run()` 仍是全量执行；刷新知识、联网结果或全部仿真时应使用默认模式。

增量执行具备以下安全条件：

- 每个 Agent 输出使用 SHA-256 内容哈希。
- 配置变化按 `configs/incremental_execution.yaml` 映射到直接失效步骤。
- 重新执行后只有输出实际变化才继续向依赖 Agent 传播。
- 未登记配置变化、工作流版本变化和核心源码/配置指纹变化会触发全量重算。
- STEP、Gmsh 和 CalculiX 等关键产物缺失时，即使输出哈希一致也必须重算。
- 文档依赖全部前序状态，避免报告与设计状态不一致。
- `design_state.incremental_execution` 和 workflow trace 记录所有命中、重算和原因。

标准月球工作流无修改增量实测 25 个步骤全部命中，约从 99.5 秒降至 0.21 秒；只修改
`long_horizon.duration_days` 时，仅重算长期规划、最终验证和报告。恢复原 7 天配置后最终验证通过。
最终 26 项快速回归、完整烟雾工作流和 UTF-8 编码检查均通过；最新源码指纹缓存下增量运行
约 `0.36 s`，25 个步骤全部命中。

上述增量机制继续有效，外部求解器和鲁棒重规划的最新状态见下一节。

## 15. 最新工作流能力：工具指纹和鲁棒重规划

该阶段工作流版本为 `0.10.0`。工程结果和缓存现在记录 8 个外部工具文件的完整 SHA-256。当前启用并
影响结果的是 GMAT R2026a、Gmsh 4.15.2 和 CalculiX；PrePoMax 2.5.0 与 ANSYS 2024 R2 当前只作为
库存证据，二进制变化不会无意义地失效日常仿真。

长期规划支持用户显式提供：

- 可见窗口开始延迟。
- 可见窗口结束提前。
- 食段两侧扩展。

MILP 在收缩窗口和扩展食段上求解。没有任务证据时不会默认增加不确定性分钟数。
`LongHorizonPlanner.replan` 可以在任意任务历元使用已完成请求、当前电池 SOC 和存储量重建
剩余计划，并输出绝对任务时间。当前事件接入状态见下一节。

最终验证：28 项快速回归、完整烟雾工作流、鲁棒发布规则和 UTF-8 编码检查通过。当前登记
8 个工具、3 个活动结果工具；最新缓存增量运行 25 个步骤全部命中，约 `0.48 s`。

## 16. 最新工作流能力：事件驱动运行状态总线

工作流版本为 `0.11.0`。`operations_event_bus.py` 和 `WorkflowRunner.process_operations_events()`
支持资源遥测、已完成请求、地面站取消与备用站切换、目标不可用、碰撞规避和分系统故障事件。
事件使用持久账本幂等去重，按时间和严重性排序，支持非关键事件防抖与关键事件抢占。

事件总线调用 `LongHorizonPlanner.replan()`，将 SOC、存储量和剩余请求带入新历元。碰撞规避作为
强制运行请求插入显式绝对时间窗口；强制任务不可行时状态为 `blocked`。返回结果列出受影响 Agent，
物理、功率、运行或推进变化会设置 `requires_full_workflow_refresh`，不能把局部时序更新当作完整
物理再认证。事件状态和账本位于任务目录 `outputs/state/operations_event_state.json` 与
`operations_event_ledger.json`。

当前尚未接入真实遥测消息代理、CCSDS 解码、FDIR 状态机和概率云量/机会模型。推荐下一周期建立
消息与遥测适配器及运行状态快照，再增加概率机会约束和故障恢复策略。

本周期最终验证：29 项快速回归、完整烟雾工作流、事件专项场景和 UTF-8 编码检查全部通过。

## 17. 最新工作流能力：遥测适配、运行快照与基础 FDIR

工作流版本为 `0.12.0`。`operations_runtime.py` 支持 JSON 遥测与外部运行消息标准化、质量和单位
门禁、每源单调序号、原子运行快照，以及基于任务显式资源边界的基础 FDIR。`WorkflowRunner` 新增
`ingest_operations_messages()` 入口。

FDIR 在 SOC 到达任务最低边界时进入 `safe`，在存储达到任务容量时进入 `degraded`。模式禁用写入
`long_horizon.runtime_disabled_modes`，MILP 和贪心回退都会遵守；资源恢复后通过
`subsystem_recovery` 可逆解除。强制任务无法执行时发布状态保持 `blocked`。快照保存于任务目录
`outputs/state/runtime_snapshot.json`。

当前输入还是规范化 JSON，不是二进制 CCSDS 包；未连接 MQTT/AMQP/Kafka，也不包含飞控认证级
故障树、冗余切换和健康估计。推荐下一周期增加 CCSDS 包适配边界与可插拔消息传输接口，并建立
更完整的 FDIR 故障/恢复动作表。

本周期最终验证：30 项快速回归、完整烟雾工作流、运行层专项测试和 UTF-8 编码检查全部通过。

## 18. 最新工作流能力：可插拔传输与 CCSDS 包边界

工作流版本为 `0.13.0`。`message_transports.py` 提供统一接收协议、进程内队列和 JSONL 传输；
`ccsds_packets.py` 解析 CCSDS Space Packet 主头并严格校验版本、长度、大小、APID、编码和消息类型。
APID `100` 与 `200` 当前分别登记为 JSON 遥测和 JSON 运行事件，14 位序号支持模回绕。

FDIR 已迁移到 `configs/operations_runtime.yaml` 显式规则表，规则包含测量字段、任务阈值路径、操作符、
优先级、状态、严重性和禁用模式动作。`WorkflowRunner.poll_operations_transport()` 可从任意实现
`MessageTransport` 的连接器取消息并进入运行闭环。

当前没有实现 CCSDS 辅助头、分段、CRC、TM/TC 链路帧、认证加密或消息代理 SDK。下一周期建议
建立传输插件注册表与可靠投递确认，并根据实际地面系统协议选择 MQTT/AMQP/Kafka 连接器；真实
飞行链接入前还必须增加经过验证的链路完整性和安全层。

本周期最终验证：31 项快速回归、完整烟雾工作流、CCSDS/传输专项测试和 UTF-8 编码检查全部通过。

## 19. 最新工作流能力：可靠投递与传输插件

工作流版本为 `0.14.0`。`message_transports.py` 新增 `TransportDelivery` 和可靠 ACK/NACK 协议；进程
内队列支持失败重投和次数记录，可靠 JSONL 只有在整批确认后才原子推进持久检查点。
`OperationsRuntimeController.poll_reliable_transport()` 在完整运行状态保存后确认，异常则逆序 NACK。

`transport_plugins.py` 提供 `memory`、`reliable_jsonl` 和可选 `mqtt` 插件。MQTT 连接器要求 SDK
支持手动 ACK，并支持 QoS、TLS、认证及 JSON/CCSDS 载荷。当前 Python 3.11 环境未安装
`paho-mqtt`，没有真实 broker 配置，因此 MQTT 尚未网络联调。

推荐下一周期增加最大重试、指数退避和死信队列；真实消息代理连接应等待用户明确 broker、主题、
QoS、TLS、认证和凭据存储策略后实施。

本周期最终验证：32 项快速回归、完整烟雾工作流、可靠投递专项测试和 UTF-8 编码检查全部通过。

## 20. 最新工作流能力：失败退避、死信与 MQTT 环境

工作流版本为 `0.15.0`。既有 Python 3.11 环境已安装 `paho-mqtt 2.1.0`，pip 缓存位于
`F:\cubeset\.cache\pip`。MQTT 插件已完成离线构造和手动 ACK 接口验证，尚未连接真实 broker。

`delivery_failure.py` 实现最大尝试次数、指数退避、最大延时和持久死信审计。默认三次尝试，起始
退避 1 秒、倍率 2、最大 30 秒。JSONL 重试次数跨进程保存；达到上限后推进主队列并写入任务目录
`outputs/state/dead_letters.jsonl`。默认只保存载荷哈希，不保存原始遥测或任务数据。

下一步真实 MQTT 联调需要用户提供 broker 地址、端口、主题、QoS、TLS、认证和凭据存储策略；在
此之前可继续开发本地故障注入、死信重放审批和运行状态恢复测试。

本周期最终验证：32 项快速回归、完整烟雾工作流、失败策略专项测试和 UTF-8 编码检查全部通过。

## 21. 最新工作流能力：时序驱动平台再定容

工作流版本为 `0.16.0`。载荷模式闭合后由 `OperationalPlatformResizingAgent` 使用 24 小时负载、
食段、效率、寿命末期衰减、姿态入射和设计裕量重新计算太阳翼与电池，再执行质量、体积、推进剂、
质心和惯量闭合。人工功率与电池值只作为初始种子，不再写死最终平台。

大型对地观测回归为 285.875 kg、主舱 1100 × 900 × 1250 mm、太阳翼 1250 W、电池 400 Wh、
有效阵面 6.25 m²；每翼三段，展开长度约 3882 mm。推进剂箱与飞轮组通过主舱包含门禁，结构材料
继续区分铝合金、CFRP/蜂窝夹层和设备等效属性。

当前仍无真实三维自动装箱、部件碰撞、收拢状态独立模型、详细铰链释放机构或完整装配接触 FEM。
阶段 CAD 是接口感知工程包络，不得直接作为制造模型。最终提交阶段再使用 ANSYS 交叉验证。

主推力器 CAD 不允许再使用固定微型图标。当前化学推力器包络由 `thrust_n` 驱动，并包含喷管出口、
喉部、安装法兰和舱内推力室。5 N、220 s 回归的喷管出口直径为 58.541 mm、长度为 79.030 mm；
这仍是总体布置包络，不是燃烧室和喷管热结构制造图。

本周期最终验证：33 项快速回归、完整烟雾工作流和 UTF-8 编码检查全部通过。

## 22. 最新工作流能力：装箱、收拢构型与机构包络

工作流版本为 `0.17.0`。`cad_layout.py` 对大型平台执行分区装箱，并将核心设备 AABB 间隙、
内部包含和载荷舱垂向净空纳入发布门禁。大型对地观测回归采用 12 mm 设备间隙，中部设备至
载荷舱净空为 134.375 mm，不再允许设备包络相互穿透。

太阳翼段数同时满足展开最大段长和主舱侧壁收拢尺寸。当前每翼四段、单段 964.506 mm、收拢堆
厚度 22 mm，并自动生成独立 `*_stowed.step`。展开和收拢任一构型失败都会阻止最终发布。

CAD 已包含设备角支架、四层甲板、贮箱支撑环、阀组、绕开飞轮的推进管路、太阳翼根部支架、
铰链销、驱动器和压紧释放包络。它们仍不是制造细节：线缆、紧固件工具空间、管路流阻、焊缝、
轴承、弹簧、预紧和释放内部件仍待后续开发。

本周期最终验证：完整大型对地观测任务、33 项快速回归、完整烟雾工作流和 UTF-8 编码检查通过。

## 23. 当前 CAD 工程等级

当前展开/收拢 CAD 评定为 **E2：接口感知初步工程模型（PDR 支撑级）**，综合评分 2.8/5。
它可以用于总体方案、分系统空间协调、初步接口和仿真准备，但不能用于 CDR、制造出图或飞行鉴定。

审查期间修正了太阳翼铰链和收拢电池片工作平面方向错误；收拢包围盒由错误的 2115.506 mm 宽
恢复为 1180 mm。新增实体包围盒与声明尺寸 0.5 mm 一致性门禁。E3 升级必须完成真实设备替换、
装配接触 FEM、紧固件/公差、机构内部、推进管路、BOM 和工程图。
# 2026-07-24 project cleanup

- `ephemeris_sources.py` and `requirements_traceability.py` were merged into `multi_agent.py`; do not recreate compatibility copies.
- `tasks/generated/` is disposable runtime output and was cleared. Named task baselines and `tasks/staging/` evidence are retained.
- Use `doc/framework/code_map.md` before adding a new root-level Python module. Prefer an existing domain owner for thin, single-caller helpers.
- The cleanup baseline passes all 55 core tests and the UTF-8 gate under Python 3.11.
# 2026-07-24 full workspace cleanup

- `F:\cubeset` contains one active codebase: `cubesat_mvp`. No duplicate legacy source project was found.
- Removed root `.cache`, the empty legacy `knowledge_base` tree, empty document/test placeholders, and duplicate promoted `tasks/staging` evidence. `.agents` is Codex-managed and may be automatically recreated; do not treat it as project source.
- Active knowledge paths are under `doc/production_raw`, `doc/case_quarantine`, `doc/extracted`, `doc/chunks`, and `doc/indexes`.
- Never delete `.git`, named task baselines, unique source documents, or current indexes during routine cleanup.
## 24. High-gain antenna physical closure

Workflow version `0.34.0` adds a general `TelecomAntennaAgent`. A declared `parabolic_reflector` is sized from frequency, requested gain, and aperture efficiency, then checked against pointing error, telecom mass allocation, focal geometry, and stowed protrusion. Missions without a declared physical high-gain architecture remain `not_applicable`; the workflow does not force a dish onto every satellite family.

The formal hundred-kilogram-class Earth-observation baseline now uses a 26 GHz, 280 mm reflector for the 35 dBi high-rate downlink. CAD includes a shallow reflector shell, feed horn, three supports, azimuth/elevation gimbals, and a mount in both deployed and stowed STEP files. X-band and S-band patch antennas remain as low-gain links. The formal state closes at 35.431 dBi achieved gain, 3.369 kg estimated antenna assembly mass, and 142 mm protrusion against a 180 mm limit.

The antenna CAD remains PDR-support level. RF pattern and feed illumination analysis, gimbal motor/bearing sizing, launch lock, sweep envelope, flexible dynamics, thermal distortion, detailed interfaces, and qualification remain future work. The versioned delivery is `tasks/large_earth_observation_stage_test/deliverables/v0.34.0_2026-07-25`.
## 25. Rate-driven antenna sizing and physical link closure

Workflow version `0.35.0` no longer treats a declared spacecraft antenna gain as sufficient evidence when a complete rate/Eb/N0 link contract exists. `TelecomLinkBudgetEvaluator` derives minimum effective transmit gain from information rate, transmit power, range, free-space loss, receiver G/T or gain plus system noise temperature, atmospheric/polarization/implementation losses, required Eb/N0, and design margin. The antenna evaluator then sizes aperture and deducts the bounded off-axis pointing loss before release.

The formal Earth-observation task uses a stage-design contract of 1200 Mbps, 26 GHz, 2500 km, 50 dBi receive gain, 500 K receiver system noise temperature, 8 dB required Eb/N0, 5.5 dB combined non-pointing losses, and 3 dB required margin. This derives 25.357 dBi minimum effective spacecraft gain. The selected 100 mm reflector achieves 26.488 dBi boresight gain, 26.458 dBi after 0.029 dB pointing loss, 12.101 dB Eb/N0, and 4.101 dB link margin. The previous 280 mm geometry remains preserved in the v0.34 delivery because it correctly met its former 35 dBi declaration but was oversized relative to the newly explicit rate contract.

The current physical link remains analytical. Ground-station product evidence, measured system noise temperature, rain-fade availability, coding/modulation implementation, full-wave RF pattern and feed optimization, and measured RF losses remain required before CDR or qualification. The v0.35 delivery is `tasks/large_earth_observation_stage_test/deliverables/v0.35.0_2026-07-26`.
## 26. Structural mechanics fidelity baseline

Workflow version `0.36.0` makes structural mechanics a primary project differentiator. The analytical structure model now evaluates independent axial-plus-lateral X/Y launch cases, von Mises and shear stress, displacement, yield and ultimate safety factors, local sandwich-panel buckling, global column buckling, and first modes about both lateral axes. Material records distinguish yield, ultimate, compression, shear and Poisson properties while preserving joint, cutout, load-path, mount and local-detail knockdowns.

CalculiX now runs coarse and refined mass-equivalent global models. Publication requires convergence of first mode, displacement and stress plus analytical-FEM first-mode correlation. For the formal Earth-observation baseline, 50/35 mm meshes differ by 0.374% in first mode, 0.466% in displacement and 15.653% in maximum stress. The refined model contains 25,250 nodes and 136,026 tetrahedra and gives a 39.384 Hz first mode.

The formal equivalent 25 mm aluminum/CFRP facesheet-aluminum honeycomb primary panel is governed by axial plus lateral-Y loading. Analytical maximum von Mises stress is 12.228 MPa; yield, ultimate, shear and local buckling safety factors are 3.238, 4.269, 3.845 and 2.329. Analytical first mode is 50.871 Hz, 29.169% above the refined FEM result and near the 30% gate. The next structural cycle must replace the solid cross-check with sandwich shell panels, concentrated equipment masses, decks and explicit joint stiffness before claiming higher fidelity. The v0.36 delivery is `tasks/large_earth_observation_stage_test/deliverables/v0.36.0_2026-07-26`.

## 27. Connected sandwich-shell structural baseline

Workflow version `0.37.0` promotes a connected CalculiX shell model to the primary global structural FEM. The model contains six connected bus faces, four internal decks, a fixed launch-adapter plane, and subsystem masses distributed over four mounting nodes per assembly. Mass elements reconcile exactly with the design mass budget; point-mass-at-one-node loading is prohibited because it creates nonphysical deck singularities and false low-frequency modes.

The primary shell uses the full `25 mm` sandwich structural depth and the internal decks use `20 mm`. The `2 mm` value remains the equivalent load-bearing facesheet thickness for strength bookkeeping; it must not be used as the sandwich bending depth. An effective sandwich density allocates 70% of the structure budget to bus panels and decks while the residual remains explicit non-panel hardware mass. This prevents both the former severe stiffness loss and artificial mass inflation.

For the formal Earth-observation baseline, the connected model has 1,040 nodes, 718 bus-shell elements, 396 deck-shell elements, and 32 distributed mass elements. Its first mode is 29.767 Hz. The fifth mode at 46.639 Hz is the identified global mode and differs by 9.074% from the 50.871 Hz analytical result. Maximum displacement is 5.863 mm, maximum von Mises stress is 4.622 MPa, yield safety factor is 8.567, and mass residual is zero. The equivalent-solid model remains a convergence cross-check. Ply-level sandwich definition, inserts, fasteners, joint/contact stiffness, random vibration, acoustic response, and final ANSYS correlation remain open before CDR fidelity.

## 28. Cross-domain deterministic robustness baseline

Workflow version `0.40.0` adds `SystemRobustnessAgent` between nominal subsystem closure and final verification. It applies a deterministic bounded worst-case envelope to mass, power generation and load, battery energy, telecom link margin, propulsion delta-v, thermal limits, payload and antenna pointing, slew rate, operational battery SOC, and data storage. The evaluator reports nominal value, worst case, limit, robust margin, normalized margin, governing domain, evidence maturity, and failed checks. The final workflow now vetoes any applicable failed robustness check.

Mass growth is only a release gate when the user explicitly declares a hard mass limit. The formal hundred-kilogram-class Earth-observation task remains mass-optimized with no fixed mass or volume upper bound, so its mass-growth check is `not_applicable`, not a hidden constraint. Current uncertainty bounds are explicit PDR assumptions and remain `pass_with_gaps` until supplier-certified tolerances and test-derived uncertainty are available.

The formal v0.40 rerun passes nominal physics, final verification, and robustness. Telecom is governing: the nominal `4.101 dB` link margin is degraded by `1.0 dB`, leaving `3.101 dB`, only `0.101 dB` above the required `3.0 dB`. This narrow margin is a priority risk and must not be hidden by weakening uncertainty assumptions. Structural deepening was intentionally paused; v0.39 modal, joint, material, and FEM results were preserved. The versioned delivery is `tasks/large_earth_observation_stage_test/deliverables/v0.40.0_2026-07-27`.

## 29. Robustness-driven recovery and specialist recalculation

Workflow version `0.41.0` adds `RobustnessRecoveryAgent` after deterministic robustness screening and before final verification. A recovery demand is created when a failed check or policy-targeted margin is inadequate. The coordinator compares bounded physical candidates, applies only explicitly allowed actions, then reruns every affected specialist state before a second robustness evaluation. User requirements, uncertainty assumptions, and evidence gates are immutable during recovery. Unsupported failed domains remain blocked rather than being repaired by changing performance estimates.

The first authorized action is `antenna_aperture_reserve`. The competing `transmit_power_growth` action is calculated and reported but cannot be automatically committed. The antenna action adds a separate gain reserve to the physical aperture contract; it does not alter the required link margin. For the formal Earth-observation task, a `1.0 dB` residual recovery target plus the existing `1.0 dB` degradation assumption produces a `2.0 dB` sizing reserve. The selected Ka-band reflector grows from `100 mm` to `120 mm`, estimated antenna mass grows by `0.020734511 kg`, and transmit power remains `80 W`.

After specialist recalculation, nominal link margin is `5.672 dB`; the telecom robust residual above the unchanged `3.0 dB` requirement is `1.672 dB`. The system governing robust item moves to thermal cold margin. CAD and the existing engineering simulation are rerun for state consistency, but structural fidelity is not deepened in this cycle. The versioned delivery is `tasks/large_earth_observation_stage_test/deliverables/v0.41.0_2026-07-27`.

## 30. Workflow and PDR-support convergence baseline

Workflow version `0.42.0` adds `WorkflowConvergenceAgent` after final verification and before document generation. The Agent evaluates eight core closure checks: mission contract, specialist consensus, physics closure, robustness closure, robustness recovery, engineering simulation, CAD geometry, and final verification. It reports software-workflow closure, PDR-support readiness, and CDR readiness separately so a passing PDR-support workflow cannot be misrepresented as manufacturing or flight readiness.

The formal hundred-kilogram-class Earth-observation baseline passes all eight core checks (`core_closure_ratio = 1.0`) and is `convergence_ready`. Software-workflow and PDR-support convergence may begin, with PDR support at `pass_with_gaps`. Requirements traceability passes and no robustness recovery remains unresolved. Generic missions without compiled requirements use `not_applicable` traceability rather than synthetic evidence.

CDR remains blocked. Seven mission-contract open items remain: electric-propulsion power allocation, solar-array deployment verification, manufacturing-level CAD/FEM interfaces, and four product-knowledge evidence gaps. Parameter promotion and system robustness remain `pass_with_gaps`, and structure maturity remains `interface_aware_detailed_envelope`, below CDR, manufacturing-release, and qualification-correlated maturity. Structural deepening was intentionally not performed.

The recommended frozen scope is workflow state interfaces, Agent registry and dependencies, physics and robustness gate semantics, mission profile schema, and versioned delivery structure. Continued engineering scope is supplier evidence and parameter promotion, test-derived uncertainty and model correlation, recovery actions beyond telecom, and manufacturing interfaces and qualification. The v0.42 delivery is `tasks/large_earth_observation_stage_test/deliverables/v0.42.0_2026-07-27`. All 47 quick regressions, the complete lunar smoke workflow, and UTF-8 checks pass under Python 3.11.

## 31. Evidence-backed task open-item closure and solar deployment physics

Workflow version `0.43.0` adds `TaskOpenItemClosureAgent`. The original mission design contract remains immutable, while a separate post-design audit evaluates every declared open item against an explicit closure contract. Supported contracts use either state conditions or product-evidence domains and maturity. Items without a contract remain open, no item may disappear silently, and failed or downgraded evidence reopens the item. Convergence assessment now consumes audited remaining items rather than treating all historical declarations as unresolved.

For the formal hundred-kilogram-class Earth-observation baseline, six of seven items close. `OPEN-PROP-001` closes because the physics-gated architecture is chemical monopropellant and electric-propulsion power is not applicable unless Hall or hybrid propulsion is selected. `OPEN-REQ-003` closes because the selected architecture is `4 x 0.5 N`, not 5 N; a future 5 N selection reopens the requirement. Optical payload, GR740-class onboard computer, battery, and deployment-mechanism knowledge items meet their declared PDR evidence targets without promoting procurement values. `OPEN-CAD-001` remains open because manufacturing-level fasteners, contacts, routing, tolerances, maintainable interfaces, and E3/CDR CAD/FEM have not been developed.

`SolarArrayDeploymentAgent` closes `OPEN-SOLAR-001` at PDR analytical maturity. It evaluates a trapezoidal 90-degree deployment, wing inertia, friction and harness torque, branch synchronization allowance, latch residual energy, root sweep clearance, cable bend radius, and a joint-softened cantilever first mode. The `branched_2x2` formal topology requires `0.550818335 N*m` per wing against `1.2 N*m` available, leaving `0.649181665 N*m` margin. Predicted latch torque is `0.012231359 N*m`, sweep clearance is `50 mm`, cable service-loop radius is `40 mm`, branch mismatch is `1 deg`, and deployed first mode is `2.284293283 Hz`; all six checks pass. These are explicit PDR assumptions pending supplier torque-speed data, nonlinear multibody and flexible-body correlation, shock and deployment testing, and cable-life evidence.

Core closure is now `9/9`, PDR support remains `pass_with_gaps`, and CDR remains blocked. Structural deepening was intentionally not performed. The 19-page v0.43 report passed visual QA and accessibility audit with zero findings. All 49 quick regressions, the complete lunar smoke workflow, and UTF-8 checks pass under Python 3.11. The versioned delivery is `tasks/large_earth_observation_stage_test/deliverables/v0.43.0_2026-07-28`; its 47 content checksums verify with zero mismatches.

## 32. Bounded non-CAD robustness recovery

Workflow version `0.44.0` extends post-design robustness recovery from telecom geometry to physical power generation and eclipse storage. `solar_array_power_reserve` derives required rated array power from attitude-coupled effective generation, average-load growth, solar-generation loss, and the configured target residual margin. `battery_capacity_reserve` derives required physical capacity from eclipse energy, eclipse-load growth, capacity loss, and the configured target residual margin. Both actions use the existing mass-volume sizing model so increased capability carries corresponding mass, active area, stowed volume, and bus-size consequences; no hidden mass or volume ceiling is introduced.

Recovery remains policy bounded. Only explicitly allowed actions can be committed, solar-array and battery growth are limited by configurable maximum fractions, unsupported domains remain blocked, and simultaneous multi-domain demands are routed to negotiation rather than silently patched. Requirements and uncertainty assumptions remain immutable. Action-specific downstream routes recalculate affected physical states and omit CAD/structural work for solar-array and battery recovery. If a downstream state explicitly fails, post-recovery robustness remains deficient, or an immutable input changes, the complete mission configuration and state transaction rolls back and the demand remains unresolved.

The formal hundred-kilogram-class Earth-observation workflow passes with the existing telecom aperture recovery and unchanged `interface_aware_detailed_envelope` CAD maturity. The generic lunar smoke workflow also passes. Solar recovery, battery recovery, growth-bound rejection, immutable-input preservation, and failed-closure rollback are covered by tests. All 50 quick regressions and the UTF-8 gate pass under the required Python 3.11 environment. CAD and structural fidelity were intentionally not deepened in this cycle.

## 33. Availability-driven deployable Ka reflector

Workflow version `0.45.0` corrects the formal Earth-observation communications architecture rather than forcing an antenna diameter from spacecraft size. The previous `80 W` spacecraft RF power and `50 dBi` ground receiver gain allowed a physically valid but ground-segment-dependent `120-280 mm` reflector. Those values lacked a ground-terminal evidence gate. The revised task-specific PDR assumption uses `40 W` RF power, `45 dBi` ground receive gain, two gateway sites, and a provisional `6 dB` Ka weather-availability margin. The ground architecture is explicitly marked pending site climate and terminal selection evidence.

The link evaluator now includes weather availability in non-pointing loss and iterates physical aperture until achieved gain minus pointing and fixed RF losses meets the requested effective gain. The nominal balanced candidate is `480 mm`. The system robustness policy then adds the existing `2 dB` physical aperture reserve without changing the user link requirement or uncertainty assumptions, producing the final `640 mm` reflector. Final effective gain is `41.40398691 dBi`, pointing loss is `1.207175428 dB`, nominal link margin is `5.037023965 dB`, and robust residual above the unchanged `3 dB` requirement is `1.037023965 dB`.

CAD now represents a deployable dual-axis reflector with separate deployed and stowed feed/support positions. Final focal length is `256 mm`, reflector depth is `100 mm`, deployed protrusion is `316 mm`, and actual stowed CAD protrusion is `155 mm` against the `180 mm` limit. Patch antennas were moved to the opposite face region, leaving `193 mm` projected clearance; payload and solar-root clearance is `80 mm`. The estimated reflector/feed/gimbal mass is `4.930194526 kg`, while the formal telecom subsystem allocation remains `18 kg`. Both deployed and stowed STEP models pass. Supplier mechanism mass, deployment dynamics, site-specific rain statistics, ground-terminal evidence, and qualification testing remain open; the result is PDR analytical geometry, not CDR or manufacturing release.

## 34. Ground-segment evidence and reflector deployment physics

Workflow version `0.46.0` adds two common specialist Agents without making Earth observation or a reflector mandatory for every mission. `GroundSegmentEvidenceAgent` requires a traceable ground architecture, station count, terminal aperture and efficiency, candidate site identifiers, availability target, rain model, evidence maturity, and source identifiers whenever a physical high-gain ground link is declared. It independently recomputes terminal aperture gain and rejects inconsistent receiver-gain assumptions. Provisional assumptions may support PDR analysis, but `cdr_release_status` remains blocked until site-specific rain statistics, selected terminal evidence, and network availability analysis exist.

`TelecomAntennaDeploymentAgent` evaluates the selected reflector after CAD and attitude dynamics are available. It models moving inertia, trapezoidal drive acceleration, hinge friction, harness torque, launch hold-down moment, latch residual energy, service-loop bend radius, feed/support synchronization, rotational flexible mode, static structural pointing deflection, and amplified line-of-sight jitter. Robustness aperture recovery now reruns ground evidence, CAD, attitude dynamics, and deployment physics so a larger recovered reflector cannot retain stale deployment margins.

For the formal `640 mm` Ka reflector, moving mass is `3.944155621 kg`, moving inertia is `0.732035283 kg*m^2`, required drive torque is `0.700998158 N*m` against `1.5 N*m`, and required hold-down moment is `348.110583468 N*m` against `500 N*m`. CAD-derived sweep clearance is `80 mm`; deployed first mode is `2.941197099 Hz`; structural line-of-sight jitter is `0.006875494 deg` against `0.05 deg`. The provisional `0.8 m` ground aperture produces `44.896983661 dBi`, consistent with the declared `45 dBi` gain under the explicit PDR tolerance. All new and existing final gates pass. CDR remains blocked by ground-site/terminal evidence and deployment supplier, flexible multibody, shock, and qualification evidence; these blockers are now explicit convergence outputs.

## 35. Dual-track convergence cycle 1

The convergence phase is planned as three primary cycles plus one defect-only buffer. Cycle 1 is complete. Capability-promotion policy `1.1` now audits seven reusable capabilities instead of only propulsion and solar-array architecture: telecom antenna geometry, ground-segment evidence, telecom antenna deployment, engineering simulation, and system robustness are also included. Promotion requires real reference profiles from at least two mission families, registered Agents, workflow integration, parameterized inputs, physical gates, explicit non-applicable behavior, and absence of task literals in common source.

The dual-track documentation generator was rewritten because its historical string literals were already corrupted and would regenerate unreadable reports. The replacement is deterministic and English-only internally. It regenerates the dual-track mechanism, requirements-verification matrix, product-evidence maturity report, and machine-readable promotion audit without reintroducing corrupted text. Lunar 12U and LEO communications regression checks explicitly confirm that the Earth-observation parabolic reflector, ground-network contract, and deployable-reflector model remain not applicable unless declared by those missions.

All seven capabilities pass the expanded audit using Earth-observation, lunar, and LEO-communications reference profiles. The 50-test quick suite, dedicated telecom deployment test, mission routing, dual-track isolation, complete generic smoke workflow, Python compilation, and UTF-8 gate pass under the required Python 3.11 environment. The deployment test has been added to the unified runner, increasing future quick suites to 51 tests. Remaining primary cycles are: full end-to-end execution of all three mission families with a common release matrix, followed by schema/release freeze and reproducibility packaging. One buffer cycle is retained only if cross-family execution exposes a material defect.

## 36. Dual-track convergence cycle 2

Cycle 2 is complete. `scripts/release/run_cross_family_release_matrix.py` now executes or reuses the large Earth-observation, lunar 12U observation, and LEO communications workflows under one release contract. It verifies mission family, central body, platform class, mission contract, physics, engineering simulation, final verification, convergence, PDR support, mission-specific telecom applicability, and cross-mission identity/output isolation. The machine-readable and human-readable baselines are `doc/framework/cross_family_release_matrix.json` and `doc/framework/cross_family_release_matrix.md`.

Cross-family execution exposed real defects rather than gate-policy defects. Legacy communications payload power keys now map into the scalable communications evaluator, and communications performance failures no longer enter optical focal-length optimization. Solar-array architecture selections are explicitly transferred into CAD state, preventing a selected branched `2x2` topology from reverting to legacy serial geometry. Internal equipment packing now includes adaptive shelf layers and treats the propulsion valve manifold as an independently cleared item. The LEO communications structure allocation was raised from a legacy areal estimate to a shell-and-deck-consistent physical estimate; local panel buckling uses local base-material stiffness rather than the global joint/load-path equivalent modulus. Analytical-to-FEM correlation now distinguishes a uniform equivalent-beam mode from a conservative lumped-mass connected-shell mode instead of forcing one incompatible modal idealization onto both models.

The lunar 12U structure allocation is `2.5 kg`, above the `2.3042 kg` physical shell/deck minimum without reducing thickness or weakening the connected-shell gate. The final LEO communications baseline has a `320 x 320 x 440 mm` bus, a physically closed `16.816721 kg` modeled mass, branched `2x2` solar arrays, passing adaptive internal layout, passing deployed and stowed STEP geometry, passing analytical structure screening, and passing Gmsh/CalculiX engineering simulation. Large Earth observation, lunar 12U observation, and LEO communications all have core closure `1.0`, final verification `pass`, convergence `convergence_ready`, and PDR support `pass_with_gaps`; CDR remains explicitly blocked by mission-specific evidence and release-level engineering gaps.

The unified 51-test quick profile passes in `102.1 s`, the engineering simulation regression covers both Earth and lunar reference profiles, the final LEO communications workflow was rebuilt from current code, and the UTF-8 gate passes under `F:\conda\envs\cubesat_env\python.exe`. Only the final primary convergence cycle remains: schema and interface freeze, reproducibility audit, and release/convergence packaging. The buffer cycle is still reserved only for a material final-audit defect.

## 37. Schema freeze and convergence release package

The third primary convergence cycle is complete. `configs/release_freeze.yaml` defines freeze contract `1.0` for workflow `0.46.0`, capability-promotion policy `1.1`, Python `3.11`, the three required mission families, required workflow state keys, and the common configuration/source interfaces whose SHA-256 fingerprints define this release baseline. Frozen scope includes workflow and Agent contracts, constraints, verification semantics, mission routing, requirements, physics, engineering simulation, CAD, the cross-family runner, the release generator, and the unified test runner.

`scripts/release/generate_convergence_release.py` performs a clean deterministic audit of Python version, release-matrix status, required mission membership, unique and dependency-ordered workflow steps, Agent registration, frozen-file existence and hashes, mission state/report/CAD existence and hashes, required state keys, and external-tool inventory/result fingerprints. It does not claim that a hash proves engineering validity; hashes preserve identity while the existing physics, simulation, verification, evidence, and convergence gates preserve meaning.

The convergence package is `doc/framework/convergence_release_v0.46.0`. It contains a human-readable release summary, machine-readable 40-plus-check reproducibility audit, and independently verifiable `CHECKSUMS.sha256`. The package references rather than duplicates large mission artifacts. Large Earth observation, lunar 12U observation, and LEO communications remain PDR-support `pass_with_gaps` with CDR explicitly blocked; schema freeze does not suppress supplier, ground-segment, manufacturing CAD, contact FEM, tolerance, qualification, or flight-evidence gaps.

The convergence release regression is integrated into the unified runner, increasing the quick suite to 52 tests. All 52 tests pass in `110.4 s`; the UTF-8 gate and independent convergence checksum verification also pass under `F:\conda\envs\cubesat_env\python.exe`. The three planned primary convergence cycles are complete. Future work should now be managed as controlled post-freeze increments or as the reserved defect buffer, not as open-ended baseline construction.

## 38. Post-freeze controlled increment baseline

The first post-freeze governance increment is complete. `configs/post_freeze_change_control.yaml` defines policy `1.0`, the immutable baseline location, approval-record directory, required change-request fields, and mandatory validation evidence. `scripts/release/audit_post_freeze_changes.py` compares every frozen interface against `schema_freeze_baseline.json` by SHA-256 and emits machine-readable and Markdown audits.

Any frozen drift blocks release. A matching approval must contain the exact baseline/proposed hashes, rationale, affected missions, and evidence for the cross-family matrix, quick regression, encoding gate, and release checksums. Even complete approval remains `approved_drift_pending_rebaseline`; it does not silently pass or rewrite the baseline. Replacing the baseline requires the explicit `scripts/release/generate_convergence_release.py --rebaseline` command after review. Ordinary convergence-package generation preserves the existing baseline.

The controlled-increment policy monitors 20 frozen files, including workflow and Agent contracts, physical/verification configuration, mission routing, core engineering models, the cross-family runner, release generator, drift auditor, and unified test runner. The initialized policy audit reports zero drift and zero pending approvals. The new regression is integrated into the quick suite, increasing it to 53 tests. This mechanism governs future reusable-workflow changes while task-only evidence and outputs remain outside the common-interface freeze unless promoted.

Final validation passes all 53 quick regressions in `104.9 s`, reports zero drift across all 20 frozen interfaces, passes the UTF-8 gate, and verifies every convergence-package checksum independently.

## 39. Final two-round task capability deepening

The user authorized at most two final task-capability rounds before complete project convergence. Both rounds are complete.

Round 1 adds `scripts/release/generate_task_capability_closure_plan.py`. It reads the three accepted mission states and converts declared open items, CDR blockers, and missing verified product attributes into mission-specific actions with priority, category, responsible role, required input, acceptance rule, and an explicit automation boundary. The result contains 18 external or release-level actions: 10 for large Earth observation, 2 for lunar 12U, and 6 for LEO communications. None is falsely marked closed. The workflow may ingest and verify future evidence, but supplier, regulatory, manufacturing, qualification, and test authority remain external.

Round 2 adds `scripts/validation/run_project_final_acceptance.py`. Its full-validation mode refreshes the cross-family matrix, executes the unified regression suite and encoding gate, regenerates the convergence package and task closure plan, audits frozen-interface drift, verifies release checksums, confirms all seven promoted capabilities, and checks all three missions for pass status and core closure `1.0`. The final accepted scope is `reproducible_multi_mission_autonomous_pdr_support`.

The transition was processed through change-control request `PF-2026-001`. Before rebaseline, the drift auditor correctly blocked release and classified the test-runner hash transition as approved but pending rebaseline. After explicit rebaseline, 22 frozen interfaces report zero drift. Final validation passes all 55 quick regressions in `109.7 s`, the UTF-8 gate, the three-family matrix, 46 release-package checks, and all 8 project-acceptance checks. The project is now fully converged for its declared scope. Further engineering work is optional mission-specific maturation or a versioned post-freeze increment; baseline construction is closed.

## 40. Post-convergence file cleanup and README refresh

The first project-organization pass removed only reproducible or empty workspace noise: the root `.cache` directory containing temporary LibreOffice profiles and an unreferenced document-render helper cache, the empty `.agents` directory, the empty and unusable `.git` directory, and generated Python `__pycache__` directories. No active code, configuration, task baseline, historical delivery, release artifact, or knowledge source was removed.

A SHA-256 comparison of all 37 manifest-registered source documents under `doc/raw`, `doc/production_raw`, and `doc/case_quarantine` found no byte-identical duplicates. The legacy `doc/raw` location remains manifest-controlled and production-approved; it is not redundant with `doc/production_raw`. The lexical index, constraint-card index, and vector index are complementary retrieval artifacts and were retained.

Both repository-level README files were replaced with current English, UTF-8-safe entry documentation covering workflow `0.46.0`, accepted scope, engineering boundaries, Python 3.11 commands, knowledge-directory semantics, release governance, and handover order. The detailed decision record is `doc/framework/project_file_cleanup.md`. The repository still has no Git history; initialization remains a separate explicit project-management decision.

## 41. Safe task-artifact cleanup

The first task-output cleanup removed only `tasks/generated`, which was empty, and `tasks/large_earth_observation_stage_test/outputs/qa`, which contained 1,309 intermediate report-render files totaling `74.1 MB`. The QA directory consisted of repeated LibreOffice profiles, render attempts, page PNGs, contact sheets, and duplicate report PDFs. No active source, configuration, test, or convergence-release reference pointed to this path.

Current task state, formal reports, CAD, engineering simulation outputs, all versioned deliverables, knowledge artifacts, and the immutable convergence package were preserved. The nested LibreOffice profile required long-path-aware deletion after standard PowerShell removal encountered a path-length error; the verified deletion target remained strictly inside the Earth-observation task QA directory. Historical deliverables remain unchanged and require a separate checksum-preserving archive plan before any relocation or deletion.

## 42. Historical Earth-observation delivery archive

The large Earth-observation deliveries from `v0.33.0` through `v0.42.0` were consolidated into `tasks/large_earth_observation_stage_test/deliverables/_archive/large_earth_observation_deliveries_v0.33.0-v0.42.0.zip`. A machine-readable manifest records the relative path, byte size, and SHA-256 of all 266 files. The ZIP SHA-256 is `99b132e43960a83bd8dc29e4e658ede07608cdd603fd4e6574bafab34f5c5b6b`.

The archive was extracted into an isolated verification directory before any source deletion. The comparison returned 266 expected and 266 actual files, with zero missing, zero extra, and zero hash mismatches. After verification, the ten source directories were removed. Their `65.43 MB` uncompressed content is preserved in a `24.76 MB` archive, saving approximately `40.67 MB`. The active `v0.43.0_2026-07-28` delivery, current workflow `0.46.0` outputs, and convergence release remain in place. Older memory entries that cite individual `v0.33.0`-`v0.42.0` directories now resolve through this archive.

## 43. v0.47 code-layout refactor preparation

The user authorized a structural code refactor that groups implementation by workflow, Agents, admission/gates, integration/environment interfaces, validation, and mission generation. A seventh `engineering` category is mandatory so reusable orbit, thermal, structural, propulsion, power, telecom, payload, operations, and CAD models do not become mission-specific code.

The dependency audit found 61 flat root modules. `multi_agent.py` imports 40 project modules, and the convergence baseline freezes 22 files, including core Python modules, release scripts, and configuration contracts. The migration must therefore be a controlled `v0.47.0` transition rather than an ordinary file move. The detailed plan is `doc/framework/code_refactor_v0.47_plan.md`.

A credential-free pre-refactor snapshot was created at `F:\cubeset\archives\code_refactor\cubesat_mvp_pre_v0.47_code_layout_2026-07-28.zip` with SHA-256 `c1aaa752dacce0ab0ff84d84bf40b4094665a520bc6658b5919c2fbee308f4fc`. It excludes `.env`, `doc`, and `tasks`. The new `spacecraft_design` package now defines the seven responsibility namespaces and a centralized path registry. No implementation module or frozen interface has been moved yet.

## 44. v0.47 logical-interface freeze and code-layout migration

The root cause of path-blocked refactoring was removed. Freeze contract `1.1` identifies each frozen interface by a stable logical ID and stores baseline path, current path, legacy paths, relocation status, and content hash separately. The drift auditor supports legacy `1.0` baselines, one-record approvals, multi-record approvals, and atomic batch change requests. A path move remains release-blocking until approved and explicitly rebaselined, but it is no longer represented as an unidentified missing file.

Sixty root implementation modules moved into `spacecraft_design/workflow`, `agents`, `gates`, `integration`, `engineering`, and `missions`; `validation` is reserved for importable validation support. Root `main.py` is the only remaining root Python entry. Twenty-one executable scripts moved into `scripts/missions`, `validation`, `release`, and `maintenance`. All source, script, and test imports now use package-qualified names. Generic engineering models remain separate from mission construction.

Automated migration initially exposed three path-identity defects: resource filenames were mistaken for module patch targets, script package imports retained old paths, and state-key paths were mistaken for Python module paths. Each was fixed at the path-semantics layer without changing expected physics or test outputs. The temporary migration utility was removed after successful completion.

Change request `PF-2026-002-v047-code-layout.yaml` records 15 exact interface transitions. Before rebaseline, the auditor reported 15 approved drifts and correctly blocked release. Explicit rebaseline created `convergence_release_v0.47.0`; 22 logical interfaces now report zero drift. Validation passes 53/53 migration-mode behavioral checks, 55/55 strict quick regressions in `111.7 s`, the three-family matrix at workflow `0.47.0`, 46 release checks, eight final acceptance checks, and the UTF-8 gate. Engineering equations, task states, PDR/CDR boundaries, and knowledge artifacts remain unchanged.

## 45. v0.48 logical configuration registry

The configuration-organization cycle adds `configs/configuration_registry.yaml` as a bootstrap registry for all 26 pre-existing YAML contracts. Each record has a stable logical ID, optional compatibility aliases, a responsibility category, the current physical path, required root keys, and an optional frozen-interface ID. The bootstrap registry intentionally does not register itself. No physical configuration was moved and no configuration value or gate threshold changed.

`spacecraft_design/integration/config_registry.py` now validates schema version, unique IDs and aliases, unique physical paths, containment under `configs`, file existence, root-key contracts, complete YAML coverage, and frozen-interface/path consistency. Critical reusable consumers now request logical IDs rather than business filenames. Project-root-aware consumers preserve isolated testability while requiring the registry whenever a formal `configs` tree exists.

Incremental execution now fingerprints every registered configuration, including nested mission profiles, plus the registry bootstrap file. External-tool configuration resolves through `integration.simulation` while preserving mission `simulation_overrides`. Operations runtime, capability promotion, mission routing/profiles, workflow Agents, celestial environment, and material loading use the same logical registry boundary.

Dedicated negative tests cover duplicate IDs and paths, path traversal, missing root keys, and unknown IDs. Configuration-registry, operations-runtime, incremental-execution, and dual-track baseline tests pass under Python 3.11. All 55 migration-mode quick regressions pass in `150.6 s`. The knowledge base, physics equations, engineering constraints, mission-family generality, and historical `v0.47.0` release artifacts remain unchanged. These changes remain in approved migration mode pending the consolidated controlled `v0.48.0` rebaseline.

## 46. Package documentation and unified operator CLI

All seven implementation subpackages now contain local English README files that define responsibility, primary modules, allowed composition, and prohibited dependency directions. `scripts/README.md` separately documents the executable adapter boundary and prevents operational scripts from becoming reusable production dependencies.

The root `main.py` is now an explicit generic design CLI with `profile`, `requirements`, and optional `agent` subcommands. Running it without arguments prints help instead of automatically invoking the configured model with a hardcoded lunar example. Existing tool functions and the LLM coordinator remain available, but model use is now deliberate and user-supplied requirements are no longer hidden behind a demonstration default.

`scripts/cli.py` provides 24 stable operator command names across design, reference missions, validation, release, and maintenance. It resolves targets through the active Python interpreter and forwards all remaining arguments unchanged. Existing direct script paths remain supported, so this is an additive compatibility layer rather than a script rewrite. `--show-command` permits non-executing target inspection.

The CLI regression checks root help, stable command listing, validation target resolution, and generic design target resolution. The architecture gate confirms that production code still has no reverse dependency on scripts. Package README completeness and UTF-8 gates pass, and all 56 migration-mode quick regressions pass in `126.7 s`. No workflow order, physics model, engineering gate, configuration value, mission profile, knowledge artifact, or historical `v0.47.0` release artifact changed. Controlled `v0.48.0` rebaseline remains pending.

## 47. User-configurable sandbox and advisory LLM review

The project now has an idempotent user sandbox shell. `sandbox-init` preserves an existing `.env` and existing request files while creating only missing templates. `sandbox-validate` checks Python 3.11, local request artifacts, chat and embedding readiness, and optional search configuration without probing the network or exposing credentials. The current local environment reports chat, embedding, and search ready.

`spacecraft_design/integration/providers.py` centralizes OpenAI-compatible JSON chat, LangChain chat, and embedding construction. Workflow, solar-array trade selection, and RAG embedding no longer instantiate provider clients independently. Provider identity comes from environment variables and unsupported providers fail explicitly. Existing model, endpoint, and credential variable names remain compatible. The English `.env.example` contains placeholders only.

`request_localization.py` is the explicit bilingual input boundary for Chinese and English mission-family, capability, lifetime, payload, orbit, resolution, revisit, and mass-limit recognition. A dedicated Chinese regression confirms direct parsing of a LEO communications mission and an Earth-observation SSO mission. Internal engineering contracts remain English.

The first human trade protocol is implemented for design-loop candidates. Every run writes JSON and Markdown candidate summaries, score breakdowns, architecture data, convergence status, and robustness status. `requests/design_decision.json` may select only a candidate that passed deterministic design rules. A user selection changes selection authority but cannot bypass downstream physics, robustness, simulation, CAD, evidence, or final-verification gates. The natural-language end-to-end regression produced three eligible candidates and the expected trade artifacts.

`DesignReviewAgent` performs an optional independent LLM review after deterministic workflow completion. The model receives a curated evidence bundle and must cite exact dotted state paths for every finding. A deterministic validator separates supported findings from unknown-path, missing-citation, or invalid-severity findings. The generated JSON and Markdown report states `advisory_only`; it cannot modify design state or grant PDR, CDR, manufacturing, qualification, or flight authority. A standalone command can review an existing state without rerunning design.

Each generated sandbox task also receives `run_manifest.json` with request identity, execution mode, provider/model identities, artifact existence, sizes, and SHA-256 values; secrets are never included. Validation passes 61/61 migration-mode quick tests in `127.8 s`, the full natural-language user-mission regression, architecture boundaries, and UTF-8. No live model or search request was made during this development cycle. Remaining sandbox increments are product- and structure-specific decision checkpoints, optional rendered PDF self-evaluation, and a final guided end-to-end demonstration before any controlled rebaseline.

## 48. Domain trade protocol and rendered self-evaluation

The sandbox decision contract now covers four classes without transferring engineering authority to the user or LLM. `design_loop_candidate` selects only converged system candidates. `solar_array_topology` and `propulsion_architecture` select only candidates that passed their deterministic domain checks; failed electric or mechanism options remain visible but unselectable. `product_candidate:<EVIDENCE_ID>` uses stable hashed candidate IDs and records review priority only. It cannot promote supplier mass, power, envelope, qualification, or interface values, and official-source and required-attribute gates remain binding.

The combined `trade_decision.json` and `trade_decisions.md` now aggregate system, solar, propulsion, and product-evidence decisions. Every user choice is replayable through `requests/design_decision.json`, and all downstream physics, energy, robustness, simulation, CAD, evidence, uncertainty, and final-verification gates remain authoritative.

Optional self-evaluation delivery now includes `docs/llm_self_evaluation.pdf` in addition to authoritative JSON and Markdown. The renderer discovers LibreOffice through `LIBREOFFICE_PATH`, `PATH`, or the existing `F:\program\env\LibreOffice\app\program\soffice.exe`. Its source file, temporary profile, and cache remain under task-local `outputs/qa` and are removed after conversion. If rendering is unavailable or fails, JSON and Markdown remain usable and deterministic workflow status is unchanged. The PDF path and status are returned to the operator, and completed PDFs are hashed in `run_manifest.json`.

A two-page A4 review sample passed visual inspection for hierarchy, clipping, overlap, and readability. Targeted design-review, renderer, manifest, design trade, solar architecture, propulsion architecture, and product-evidence tests pass under Python 3.11. All 62 migration-mode quick regressions pass in `147.7 s`, and the UTF-8 gate passes. Knowledge-base content and historical `v0.47.0` release artifacts remain unchanged.

## 49. Guided end-to-end sandbox acceptance

The recommended new-user path is now `scripts/cli.py sandbox-design`. It implements a recoverable two-pass session rather than hiding trade decisions inside a single automatic run. Pass one creates a deterministic baseline and reads eligible candidates from `trade_decision.json`. Pass two records only confirmed eligible choices in `requests/design_decision.json`, incrementally re-evaluates affected domains, and publishes `guided_design_session.json` only after report, state, traceability, STEP CAD, manifest, physics, engineering simulation, convergence, and final-verification acceptance checks succeed. Product-evidence candidates remain unselected by default because preference cannot substitute for verified supplier evidence.

Recovery state is stored in `requests/guided_session_state.json` without credentials. Resume is rejected if the natural-language request hash or LLM-review mode changes, preventing an interrupted session from silently continuing under a different design contract. The final guided receipt is hashed into `run_manifest.json`, and stale blocked snapshots are cleared only after successful publication. Failed workflows retain `blocked_design_state.json` and `blocked_workflow_trace.json` so Agent outputs and denying rules remain inspectable without granting publication authority.

The real default Earth-observation demonstration exposed and corrected several root causes. A generic Earth-observation request without an explicit U-size no longer inherits legacy 6U or 12 kg limits; it uses unconstrained-volume, mass-optimized sizing driven by payload, power, thermal, propulsion, materials, packing, and deployment. Mission lifetime phrases such as `two-year mission lifetime` compile to 730 days. Physical sizing now closes the internal layout before downstream CAD, including battery, avionics, reaction wheels, propellant tank, propulsion controller, valve manifold, payload separation, thruster keepout, and clearance. An unresolved layout returns an explicit failed state instead of crashing. Structure sizing now includes the load-bearing shell and four internal decks, bringing allocated and connected-shell FEM mass into physical agreement without weakening modal or strength limits.

Request `529c6e30f98a` completed with a `320 x 320 x 460 mm` bus. Physics, final verification, external Gmsh/CalculiX engineering simulation, and convergence all pass. The accepted deterministic choices are `design_loop_candidate = baseline`, `solar_array_topology = branched_2x2`, and `propulsion_architecture = chemical_monopropellant_4x0.5N`. The guided receipt status is `accepted`; its original SHA-256 is `c466979a9dbdaada154603741cfd71caacecf5c5b8b633d0d6b340afd2af6893`.

The live advisory review returned a string where a list was required, noncanonical `major` and `minor` severities, and numeric array-index evidence paths. The deterministic review boundary now normalizes string/list fields, maps severity aliases conservatively, accepts exact numeric indexes, and continues rejecting wildcard or nonexistent paths. The already-returned review was repaired locally without retransmitting design state: 344 single-character limitation entries were joined into one limitation, JSON and Markdown were regenerated, and the PDF was reduced from malformed 10 pages to a visually inspected three-page A4 document. Unsupported findings remain rejected and advisory; no LLM result can change deterministic gate authority.

Validation passes all nine targeted guided-session, localization, requirements, physical sizing, platform resizing, detailed CAD, design-review, CLI, and smoke tests. The unified migration-mode quick profile passes all 63 tests in `155.7 s`, and the UTF-8 gate passes under `F:\conda\envs\cubesat_env\python.exe`. Knowledge-base content and historical `v0.47.0` release files remain unchanged. The consolidated controlled `v0.48.0` rebaseline is still intentionally pending.

## 50. Controlled v0.48.0 sandbox rebaseline

The consolidated post-refactor sandbox increment is now formally frozen as workflow `0.48.0`. The release scope includes the logical configuration registry, categorized package layout, unified operator CLI, editable provider sandbox, localized natural-language request boundary, deterministic trade decisions, guided two-pass recovery flow, advisory LLM self-evaluation, generic unconstrained Earth-observation sizing, layout-aware physical closure, connected shell-and-deck structural mass conservation, safe CAD layout failure, and blocked workflow state retention.

Release tooling no longer embeds `convergence_release_v0.47.0` in operational code. The convergence generator derives its output directory from `configs/release_freeze.yaml`; final acceptance derives the active release from `configs/post_freeze_change_control.yaml`; convergence tests derive the version from the freeze contract; and dual-track documentation derives the workflow version from `configs/workflow.yaml`. A missing versioned baseline now requires the explicit `--rebaseline` flag instead of being initialized by an ordinary release-generation command.

Before rebaseline, the three-family matrix passed at `0.48.0`, and 62 behavioral checks passed in pending-rebaseline mode in `154.9 s`. Change request `PF-2026-003-v048-guided-sandbox` records exact baseline and proposed hashes for ten frozen interfaces: workflow contract, mission profiles, mission routing, multi-Agent workflow, requirements compiler, engineering simulation, spacecraft CAD facade, convergence release command, project acceptance command, and regression runner. The post-freeze auditor confirmed all ten as `approved_drift_pending_rebaseline`; no unapproved drift remained.

The explicit rebaseline created `doc/framework/convergence_release_v0.48.0`. Its reproducibility audit passes all 46 checks. The active schema baseline contains 22 frozen logical interfaces, and the post-freeze audit reports zero drift. Strict validation passes all 65 quick-profile tests in `157.7 s`; project final acceptance passes all eight checks with scope `reproducible_multi_mission_autonomous_pdr_support`; the UTF-8 gate passes. Earth observation, lunar 12U observation, and LEO communications remain accepted for PDR support with explicit CDR blockers. No knowledge-base source or historical `v0.47.0` release artifact was changed.

## 51. Offline new-user sandbox handover acceptance

The first post-v0.48 delivery increment closes the remaining operator-handover gap without changing any frozen interface. Idempotent creation and local-readiness logic moved from `scripts/maintenance/sandbox_environment.py` into reusable `spacecraft_design/integration/sandbox_setup.py`; the script remains a thin adapter and continues to re-export the original functions for compatibility. Existing `sandbox-init` and `sandbox-validate` behavior is unchanged.

`scripts/cli.py sandbox-acceptance` now provides a single offline proof that another user can take over the sandbox. It deliberately does not read `.env`, report credentials, or contact chat, embedding, or search services. Its ten deterministic checks cover Python 3.11, replaceable chat/embedding/search configuration surfaces, placeholder-only credentials in `.env.example`, `.env` exclusion through `.gitignore`, required operator and workflow files, editable natural-language request and decision files, creation of exactly three user-owned files, preservation on repeated initialization, active v0.48.0 release checksums, and the no-network/no-secret contract.

The acceptance outputs are `doc/framework/sandbox_delivery_acceptance.json` and `doc/framework/sandbox_delivery_acceptance.md`; both report `pass`, ten checks, zero failures, and `secrets_included = false`. `doc/framework/sandbox_handover_guide.md` documents the minimum user sequence: verify delivery offline, initialize user files, replace provider settings, validate local readiness, edit one natural-language mission request, run guided design, and collect the report/state/traceability/STEP/trade/receipt/manifest/self-review delivery.

Targeted provider configuration, sandbox delivery, CLI, and architecture tests pass. The unchanged strict release suite passes all 65 tests in `157.8 s`, project final acceptance remains `accepted_for_project_convergence`, the UTF-8 gate passes, and all 22 frozen v0.48.0 interfaces retain zero drift. This increment is additive delivery tooling and does not claim unattended CDR, manufacturing, qualification, procurement, regulatory, or flight-release authority.

## 52. LLM continuity audit and split sandbox distribution

Before packaging, all local LLM-related generation state was audited for interruption caused by the reported cloud-platform pause. `requests/guided_session_state.json` identifies request `529c6e30f98a` as `completed`; its guided receipt is `accepted`, and the advisory review is `completed_with_unsupported_findings`. JSON, Markdown, and the repaired three-page PDF exist and are hashed in the run manifest. No active Python or LibreOffice process, blocked runtime marker, temporary partial file, or recoverable guided stage is waiting for a model response.

Three other generated directories are not pending LLM work. `269040f58b53` is the deterministic user-mission regression referenced by `tests/workflow/test_user_mission_design.py`; it has passing physics and final verification, `convergence_ready`, and no LLM review request. `7e2083035a0d` and `ee203b54f8d3` are orphan requirements/CAD or compilation development artifacts without guided receipts or review outputs. The audit conclusion is `no_interrupted_authoritative_llm_generation_detected`. Provider configuration reports chat, embedding, and search ready without exposing credentials, but no live endpoint probe was made, so current cloud service availability is not claimed.

The handover is now split into two whitelist-built archives. The core profile contains code, configuration, tests, operator scripts, request templates, framework documentation, and the active release package while excluding `.env`, Git data, caches, generated tasks, guided recovery state, and historical deliveries. The knowledge profile contains production and approved legacy raw sources, extracted text, chunks, keyword/constraint/vector indexes, document manifest, and references while excluding `doc/case_quarantine`.

The knowledge package contains 72 files and compresses `839642790` bytes to `597361355` bytes. Both archives have a full source-file manifest, archive SHA-256 sidecar, and successful ZIP CRC scan. The final core archive is also extracted into an isolated directory and tested under a cleared provider environment: `sandbox-acceptance` passes, `sandbox-init` creates only `.env` because request templates are packaged, and `sandbox-validate` correctly returns `configuration_required`. QA extraction directories are removed afterward. Distribution details are recorded in `doc/framework/sandbox_distribution.md` and `doc/framework/sandbox_distribution_acceptance.md`.

## 53. Formal LLM self-evaluation coverage freeze gate

The project may return to version-convergence work, but a new final-freeze requirement is not yet satisfied: every formal latest reference mission must have a corresponding standalone advisory LLM self-evaluation in JSON, Markdown, and PDF. `scripts/validation/audit_self_evaluation_coverage.py` reads the active cross-family release matrix and checks exact task-root artifact paths. The stable CLI command is `scripts/cli.py validate-self-reviews`.

Current formal coverage is `0/3`. `large_earth_observation_stage_test`, `lunar_12u_stage_test`, and `leo_communications_demo` all have current design state, detailed report, STEP CAD, passing physics, passing engineering simulation, passing robustness, passing final verification, and `convergence_ready`; none has `outputs/state/llm_self_evaluation.json`, `docs/llm_self_evaluation.md`, and `docs/llm_self_evaluation.pdf`. Large Earth observation has deterministic CAD maturity and capability audits, but those are not equivalent to the requested model self-review. LEO communications also contains an older unreviewed model draft, which is explicitly not an accepted self-evaluation.

The guided generated request `529c6e30f98a` remains the only complete example with all three advisory review formats. Its existence proves the review pipeline, validator, PDF renderer, and manifest integration work, but it does not cover the three formal release baselines. The coverage audit therefore reports `blocked`, three missing reports, while explicitly preserving deterministic engineering authority.

The active v0.48.0 release remains valid and all 22 frozen interfaces retain zero drift. Final convergence should proceed in this order: generate the three formal advisory reports when the configured model endpoint is available; rerun `validate-self-reviews` until coverage is `3/3`; rerun strict validation and release checksums; rebuild the core distribution because the current archive predates this coverage gate; then establish the next controlled final baseline.

## 54. Formal LLM self-evaluation coverage closure

The user explicitly authorized transmission of the three formal design-state evidence bundles to the configured OpenAI-compatible endpoint using model `deepseek-v4-pro`. Only curated design-state evidence was sent. Credentials, `.env`, the full knowledge base, and unrelated task files were excluded.

All three formal missions now have standalone `llm_self_evaluation.json`, `llm_self_evaluation.md`, and `llm_self_evaluation.pdf` artifacts. Large Earth observation completed with one supported and five rejected unsupported findings; lunar 12U observation completed with three supported and three rejected unsupported findings; LEO communications completed with two supported and seven rejected unsupported findings. Unsupported findings failed exact evidence-path validation and have no engineering authority.

The coverage audit now reports `pass`, `3/3` complete, and `0` missing. It records the byte size and SHA-256 of every JSON, Markdown, and PDF artifact. All ten PDF pages were rendered and visually inspected: four pages for large Earth observation, three for lunar 12U, and three for LEO communications. No clipping, overlap, or character-per-bullet corruption was found.

Post-generation validation passes the standalone CLI entrypoint test, all 65 quick regressions in `168.9 s`, the UTF-8 text gate, and the post-freeze audit. All 22 frozen v0.48.0 interfaces retain zero drift. The earlier section 53 remains as the historical pre-generation blocked state; this section supersedes it as the current project state. The formal self-evaluation freeze gate is closed, while deterministic physics, energy, robustness, evidence, simulation, CAD, uncertainty, and final-verification gates remain authoritative.

## 55. Final controlled v0.49.0 convergence

The final convergence cycle advances the reusable sandbox from workflow `0.48.0` to `0.49.0`. The version increment is deliberately narrow: it does not change mission physics, sizing, Agent negotiation, CAD geometry, simulation equations, material properties, or mission-family routing. It promotes two already validated delivery capabilities into formal release requirements: complete advisory self-evaluation coverage for all latest reference missions and offline sandbox handover acceptance.

`scripts/validation/run_project_final_acceptance.py` now runs and verifies the `3/3` formal self-evaluation gate and the `10/10` offline sandbox delivery gate. `scripts/validation/run_tests.py` includes the dedicated self-evaluation coverage regression. `scripts/release/generate_convergence_release.py` requires each formal mission's self-evaluation JSON, Markdown, and PDF and records SHA-256 fingerprints for all three formats alongside state, detailed report, CAD, and external-tool fingerprints.

Change request `PF-2026-004-v049-final-convergence` records four exact frozen-interface transitions. The pre-rebaseline auditor reported four approved drifts and no unapproved drift. Migration-mode validation passed `63/63` checks in `171.9 s`. The cross-family matrix passed at workflow `0.49.0` with all three mission families retaining core closure `1.0` and explicit CDR blockers.

The explicit rebaseline created `doc/framework/convergence_release_v0.49.0`. It passes all 55 reproducibility checks. Strict validation passes `66/66` in `169.9 s`; project final acceptance passes `10/10`; the UTF-8 gate passes; and all 22 frozen logical interfaces report zero drift. This is the final controlled project baseline for `reproducible_multi_mission_autonomous_pdr_support`. Further code or contract changes require a new versioned post-freeze change request rather than silent modification of v0.49.0.

## 56. Portable new-user onboarding correction

The post-freeze documentation review found three usability defects that did not affect engineering behavior but would impede an unfamiliar operator. The outer `F:\cubeset\README.md` still described workflow v0.47.0 and incorrectly stated that Git was not initialized. The handover guide assumed the original absolute F-drive Python path without explaining how another user creates the Python 3.11 environment. The packaged decision template retained three choices from the accepted demonstration, which could make a new mission appear to begin from a clean automatic selection while actually replaying inherited preferences.

The outer entry document now points to workflow v0.49.0, the current acceptance results, the Git state, and the correct reading order. `doc/framework/sandbox_handover_guide.md` now supports both the original workstation interpreter and a portable Conda installation from `environment.yml`, documents optional external tools, identifies the generated task delivery structure, and adds troubleshooting for configuration, Python version, missing knowledge files, interrupted sessions, PDF rendering, and external simulation backends. `requests/design_decision.json` is reset to an empty object so first-time operation uses deterministic recommendations unless the user explicitly selects an eligible trade. `requests/guided_session_state.json` is ignored by Git because it is local recovery state rather than a reusable source artifact.

The offline sandbox delivery gate remains `10/10`, CLI entrypoints and UTF-8 validation pass, and all 22 frozen v0.49.0 interfaces retain zero drift. These changes improve handover readability without changing the frozen engineering workflow, physics authority, release scope, or knowledge content.

The first clean-package blind-test preparation exposed a Windows-specific input-boundary defect: PowerShell 5 and some Windows editors save UTF-8 files with a byte-order mark, while the decision and request readers used strict `utf-8`. This caused `sandbox-acceptance` to reject an otherwise valid `{}` decision file before the mission run. User-owned text and JSON loading is now centralized in `spacecraft_design/integration/sandbox_setup.py` with `utf-8-sig`, which accepts both BOM and non-BOM UTF-8. Guided design, decision loading, and delivery validation share that boundary, and regressions cover Chinese BOM text and JSON.

After that correction, the clean-package blind test ran an unseen 600 km polar-orbit AIS and ADS-B maritime and aviation traffic-monitoring request. Installation, provider readiness, guided execution, deterministic gates, report, state, traceability, STEP CAD, trade record, run manifest, and receipt all completed. Semantic review failed: the compiler classified the request as Earth observation, left the payload unresolved, substituted multispectral optical defaults, and retained a legacy `unit_size: 6` field even though no active mass limit was applied. The result is recorded as `operational_pass_semantic_gap` in `doc/framework/new_user_blind_test_v0.49.0.md` and must not be represented as a valid AIS/ADS-B engineering design. The v0.49.0 declared three-family scope remains valid; RF traffic monitoring requires a future versioned capability increment.

## 57. Post-freeze large Earth-observation CAD demonstration visualization

The latest large Earth-observation engineering geometry remains frozen and unchanged. A task-specific post-processing entrypoint now exists at `scripts/visualization/render_large_eo_demo.py`. It imports the authoritative deployed and stowed STEP files, applies category/material-aware presentation colors, overlays procedural solar-cell and busbar lines in the PNG renders, and exports colored STEP derivatives without changing solid geometry.

The deployed source maps to the 97 components in `design_state.json`. The stowed source contains 99 solids because its generator creates one folded-hinge solid for each of four stacked panels on each side, whereas the deployed component list contains two spanwise fold hinges per side. The renderer records this distinction explicitly instead of truncating or silently pairing the wrong entities. Both colored STEP derivatives were re-imported with CadQuery and retained 97 and 99 solids respectively.

The demonstration directory is `tasks/large_earth_observation_stage_test/deliverables/demo_visualization_v1`. It contains six 1920 x 1080 views, a contact sheet, deployed and stowed colored STEP assemblies, a README, and a SHA-256 manifest. Visual inspection confirmed readable deployed, solar-array, antenna/payload, internal-cutaway, launch-stowed, and side-stowed views. On the available AMD OpenGL driver, VTK offscreen rendering must use zero multisamples and no FXAA; enabling the original 8x multisampling combination produced black frames despite valid geometry.

This is presentation-only work after the `v0.49.0` tag. It does not alter dimensions, mass properties, material assignments, interfaces, physics, simulation results, deterministic gates, or release authority, and the existing `v0.49.0` tag must not be moved.

## 58. Final project handover closure

The project is now closed for the accepted scope `reproducible_multi_mission_autonomous_pdr_support`. `doc/framework/project_development_summary_v0.49.0.md` summarizes the delivered architecture, demonstrated mission families, engineering authority, demonstration CAD boundary, and inheritance rules. `doc/framework/final_handover_checklist_v0.49.0.md` provides the baseline identity, distribution profiles, new-user startup sequence, evidence map, and immutable-change rule.

The complete final acceptance passed with 66/66 regressions, 10/10 project checks, 55/55 convergence-release checks, 3/3 formal self-evaluations, 10/10 offline sandbox checks, UTF-8 compliance, and all 22 frozen logical interfaces at zero drift. The 18 remaining task actions are external CDR, supplier, qualification, regulatory, manufacturing-interface, or model-correlation closures and are not unfinished MVP workflow implementation.

Both v0.49.0 distribution profiles were rebuilt from explicit whitelists. ZIP CRC, exact member sets, per-file and archive SHA-256, forbidden-path exclusion, and placeholder-only `.env.example` values passed. An isolated core extraction passed offline acceptance and initialization. After clearing inherited host provider variables, cold validation correctly returned `configuration_required`, proving that the archive contains no working credential while preserving replaceable provider configuration.

The engineering tag `v0.49.0` remains immutable at commit `42b70d2dd3244a9e5b145ddd8a706cbdd509a0f3`. The final additive documentation and presentation commit is identified separately by `v0.49.0-project-handover`; it does not change the workflow version or frozen engineering baseline. Future engineering behavior belongs to a new controlled version.
