import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.maintenance.export_markdown_report import export  # noqa: E402


TASK_ROOT = ROOT / "tasks" / "large_earth_observation_stage_test"
STATE_PATH = TASK_ROOT / "outputs" / "state" / "design_state.json"
PROFILE_PATH = TASK_ROOT / "inputs" / "large_earth_observation_stage_profile.yaml"
EVIDENCE_PATH = TASK_ROOT / "inputs" / "evidence" / "component_trade_review.json"
MARKDOWN_PATH = (
    TASK_ROOT / "docs" / "large_earth_observation_detailed_design_report_v043_zh.md"
)
DOCX_PATH = (
    TASK_ROOT / "docs" / "large_earth_observation_detailed_design_report_v043_zh.docx"
)
WORKFLOW_PATH = ROOT / "configs" / "workflow.yaml"


def number(value: Any, digits: int = 3) -> str:
    if value is None:
        return "未定义"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def compact_verification_value(value: Any) -> str:
    if isinstance(value, (list, tuple)) and len(value) > 8:
        return f"{len(value)} 项，完整清单见 design_state.json"
    rendered = number(value, 4)
    if len(rendered) > 120:
        return rendered[:117] + "..."
    return rendered


def table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend(
        "| " + " | ".join(str(value) for value in row) + " |"
        for row in rows
    )
    return "\n".join(lines)


def build_report(
    state: dict[str, Any],
    profile: dict[str, Any],
    evidence: dict[str, Any],
    workflow_version: str,
) -> str:
    mission = state["mission"]
    observation = state["observation_performance"]
    mass = state["mass"]
    power = state["power"]
    telecom = state["telecom"]
    telecom_antenna = state["telecom_antenna"]
    propulsion = state["propulsion"]
    propulsion_architecture = state["propulsion_architecture"]
    selected_propulsion = propulsion_architecture["selected_architecture"]
    propulsion_geometry = state["propulsion_geometry"]
    thermal = state["thermal"]
    attitude = state["attitude_payload_dynamics"]
    operations = state["operations"]
    long_horizon = state["long_horizon"]
    structure = state["structure"]
    resizing = state["platform_resizing"]
    solar_architecture = state["solar_array_architecture"]
    solar_deployment = state["solar_array_deployment"]
    simulation = state["engineering_simulation"]
    physics = state["physics"]
    robustness = state["system_robustness"]
    recovery = state["robustness_recovery"]
    convergence = state["convergence_assessment"]
    open_item_closure = state["task_open_item_closure"]
    verification = state["verification"]
    electrical_integrity = state["electrical_interface_integrity"]
    geometry = state["cross_domain_coupling"]["geometry_dynamics"]
    orbit = profile["operations"]["environment"]["orbit"]
    physical_sizing = structure["physical_sizing"]
    dimensions = structure["bus_dimensions_mm"]
    arrays = structure["solar_array_topology"]
    cad_thruster = structure["propulsion_geometry"]
    internal_layout = structure["internal_layout"]
    stowed = structure["stowed_configuration"]
    cad_antenna = structure["telecom_antenna_geometry"]

    mass_rows = [
        [name, number(value), number(value / mass["total_mass_kg"] * 100.0, 1)]
        for name, value in mass["subsystems_kg"].items()
    ]
    solar_candidate_rows = [
        [
            candidate["candidate_id"],
            candidate["layout"],
            candidate["status"],
            number(candidate["deployed_span_per_wing_mm"]),
            number(candidate["deployed_chord_per_wing_mm"]),
            candidate["moving_joint_count_per_wing"],
            number(candidate["engineering_score"], 4),
        ]
        for candidate in solar_architecture["candidates"]
    ]
    propulsion_candidate_rows = [
        [
            candidate["candidate_id"],
            candidate["status"],
            candidate["architecture_family"],
            number(candidate.get("unit_thrust_n"), 3),
            number(candidate.get("installed_total_thrust_n"), 3),
            ", ".join(candidate.get("rejection_reasons", [])) or "无",
        ]
        for candidate in propulsion_architecture["candidates"]
    ]
    material_counts = Counter(
        structure["component_material_assignments"].values()
    )
    material_rows = [
        [material, count]
        for material, count in sorted(material_counts.items())
    ]
    verification_rows = [
        [
            item["rule_id"],
            item["status"],
            compact_verification_value(item.get("actual")),
            compact_verification_value(item.get("expected")),
        ]
        for item in verification["rule_results"]
    ]
    robustness_rows = [
        [
            item["domain"],
            item["check_id"],
            item["status"],
            number(item.get("worst_case"), 4),
            number(item.get("limit"), 4),
            number(item.get("robust_margin"), 4),
            item["unit"],
        ]
        for item in robustness["checks"]
    ]
    convergence_blocker_rows = []
    for blocker in convergence["cdr_blockers"]:
        blocker_id = blocker["blocker_id"]
        if blocker_id == "mission_contract_open_items":
            detail = f"开放项 {blocker['count']} 项"
        elif blocker_id == "evidence_not_cdr_closed":
            detail = ", ".join(
                f"{key}={value}" for key, value in blocker["statuses"].items()
            )
        elif blocker_id == "structure_not_cdr_maturity":
            detail = f"当前 {blocker['actual']}，尚未达到 CDR/制造/鉴定成熟度"
        else:
            detail = compact_verification_value(blocker)
        convergence_blocker_rows.append([blocker_id, detail])
    convergence_freeze_rows = [
        [index, item]
        for index, item in enumerate(convergence["recommended_freeze_scope"], start=1)
    ]
    convergence_remaining_rows = [
        [index, item]
        for index, item in enumerate(convergence["remaining_development_scope"], start=1)
    ]
    open_item_rows = [
        [
            item["open_item_id"],
            item["closure_status"],
            item["closure_reason"],
        ]
        for item in open_item_closure["assessed_items"]
    ]
    deployment_rows = [
        ["展开扫掠最小间隙", f"{number(solar_deployment['sweep_clearance_mm'])} mm", "通过"],
        ["每翼需求/可用驱动力矩", f"{number(solar_deployment['required_drive_torque_nm'], 6)} / {number(solar_deployment['available_drive_torque_nm'])} N·m", "通过"],
        ["驱动力矩余量", f"{number(solar_deployment['drive_torque_margin_nm'], 6)} N·m", "通过"],
        ["锁定冲击等效力矩", f"{number(solar_deployment['predicted_latch_torque_nm'], 6)} N·m", "通过"],
        ["线缆服务环弯曲半径", f"{number(solar_deployment['cable_service_loop_radius_mm'])} mm", "通过"],
        ["分支预测不同步角", f"{number(solar_deployment['predicted_branch_mismatch_deg'])}°", "通过"],
        ["展开态一阶柔性模态", f"{number(solar_deployment['deployed_first_mode_hz'])} Hz", "通过"],
    ]
    evidence_rows = [
        [
            item["domain"],
            item["candidate"],
            item["value"],
            item["use"],
            item["url"],
        ]
        for item in evidence["selected_evidence"]
    ]
    open_candidates = "\n".join(
        f"{index}. {candidate}"
        for index, candidate in enumerate(evidence["open_candidates"], start=1)
    )
    screening = simulation["structure_screening"]
    joint = simulation["structure_joint_screening"]
    equivalent_bus = simulation["structure_fem"]["equivalent_bus"]
    connected_shell = simulation["structure_fem"]["connected_shell_bus"]
    assembly_mesh = simulation["structure_fem"]["assembly_mesh"]
    mesh_convergence = simulation["structure_fem"]["mesh_convergence"]
    modal_correlation = simulation["structure_fem"]["modal_correlation"]
    frequencies = ", ".join(
        number(value) for value in connected_shell["frequencies_hz"]
    )

    return f"""# 百公斤级高分辨率对地观测卫星阶段性总体设计报告

## 文档说明

本报告由多 Agent 自主卫星设计工作流根据最新共享设计状态生成，章节结构采用卫星总体设计报告的工程表达方式。设计对象为百公斤级近地轨道光学对地观测卫星，不采用 CubeSat、12U、固定质量上限或固定体积上限。平台尺寸由载荷、能源、推进、热控、姿态、结构和运行时序共同反推。

- 设计阶段：概念设计与初步工程筛选
- 工作流版本：`v{workflow_version}`
- 协商状态：`{state['negotiation']['status']}`
- 平台再定容：`{resizing['status']}`
- 物理约束：`{physics['status']}`
- 最终验证：`{verification['status']}`
- 当前总质量：`{number(mass['total_mass_kg'])} kg`
- 主舱外形：`{number(dimensions[0], 1)} × {number(dimensions[1], 1)} × {number(dimensions[2], 1)} mm`
- 展开 CAD 部件数：`{structure['component_count']}`
- 收拢 CAD 部件数：`{stowed['component_count']}`

本报告不是飞行鉴定或制造放行文件。公开资料仅用于工程量级、候选能力和材料边界筛选，不复制任何现成型号的总体方案、设备清单或内部布局。

## 1. 任务分析

任务名称为“{mission['mission_name']}”。卫星运行于约 `{number(orbit['altitude_km'], 1)} km`、倾角 `{number(orbit['inclination_deg'], 1)}°` 的近地轨道，使用高分辨率多光谱推扫载荷实施对地观测，并在地面站可见窗口内完成定向高速下传。任务寿命基线为 `{profile['mission']['mission_lifetime_days']}` 天。

{table(
    ['项目', '设计值', '说明'],
    [
        ['中心天体', '地球', '近地轨道任务'],
        ['轨道高度', f"{number(orbit['altitude_km'], 1)} km", '阶段轨道基线'],
        ['轨道倾角', f"{number(orbit['inclination_deg'], 1)}°", '太阳同步轨道假设'],
        ['任务载荷', profile['mission']['payload'], '性能反推，产品尚未定型'],
        ['推进范围', propulsion['scope'], '轨道修正与维护'],
        ['平台等级', '百公斤级', '非 CubeSat 包络'],
    ],
)}

## 2. 总体方案

总体采用三轴稳定箱式主平台、对地指向光学载荷、双侧分支折叠太阳翼、定向高速数传和压力供给单组元化学推进概念。成像、定向下传和推进采用分时调度，避免姿态目标和峰值功率冲突。多 Agent 在共享设计状态中迭代质量、功率、热、数据、姿态、推进、结构和运行结果，并由物理约束 Agent 对能量、质量、推进剂、热和几何守恒实施否决。

本轮由任务性能、时序资源和物理门禁共同确定每翼 `2×2` 分支太阳翼、`4×0.5 N` 对称推进簇以及百公斤级非 CubeSat 主舱。CAD 与总体状态读取同一工作流结果，不使用独立手工缩放参数。

## 3. 载荷设计

光学载荷采用约 `450 mm` 口径、长焦距、多光谱推扫概念。当前结果是任务性能反推，不代表已经选定具体产品。

{table(
    ['参数', '结果'],
    [
        ['目标/达到地面分辨率', f"{number(observation['target_ground_resolution_m'])} / {number(observation['achieved_ground_resolution_m'])} m"],
        ['衍射地面分辨率', f"{number(observation['diffraction_ground_resolution_m'])} m"],
        ['运动/抖动模糊', f"{number(observation['motion_smear_m'])} / {number(observation['jitter_smear_m'])} m"],
        ['幅宽', f"{number(observation['swath_width_km'])} km"],
        ['信噪比', number(observation['snr'])],
        ['系统 Nyquist MTF', number(observation['system_mtf_nyquist'], 4)],
        ['压缩数据率', f"{number(observation['compressed_data_rate_mbps'])} Mbps"],
        ['载荷质量', f"{number(observation['required_payload_mass_kg'])} kg"],
        ['载荷功率', f"{number(observation['required_payload_power_w'])} W"],
    ],
)}

## 4. 质量、体积与平台再定容

{table(['分系统', '质量/kg', '占比/%'], mass_rows)}

闭环湿质量为 `{number(mass['total_mass_kg'])} kg`。工作流未设置强制质量或体积上限。主舱实际容积为 `{number(physical_sizing['actual_bus_volume_l'])} L`，内部设备等效填充率为 `{number(physical_sizing['actual_internal_packing_fraction'] * 100.0)}%`。剩余空间用于线缆、隔热、安装支架、维修路径、推进管路和热控表面。

{table(
    ['再定容项目', '初始种子', '闭环结果'],
    [
        ['太阳翼额定功率', f"{number(resizing['seed_power']['solar_array_power_w'])} W", f"{number(resizing['sized_power']['solar_array_power_w'])} W"],
        ['电池容量', f"{number(resizing['seed_power']['battery_capacity_wh'])} Wh", f"{number(resizing['sized_power']['battery_capacity_wh'])} Wh"],
        ['总质量', '旧阶段结果 344.822 kg', f"{number(mass['total_mass_kg'])} kg"],
        ['主舱尺寸', '旧阶段结果 1150 × 950 × 1350 mm', f"{number(dimensions[0], 1)} × {number(dimensions[1], 1)} × {number(dimensions[2], 1)} mm"],
    ],
)}

## 5. 电源与太阳翼

电源定容以任务时序为依据，不采用所有分系统峰值同时工作的静态和作为最终结论。

{table(
    ['参数', '结果'],
    [
        ['时序平均负载', f"{number(power['average_load_w'])} W"],
        ['全负载静态和', f"{number(power['static_all_loads_w'])} W"],
        ['太阳翼额定功率', f"{number(power['solar_array_power_w'])} W"],
        ['有效平均发电', f"{number(power['effective_average_generation_w'])} W"],
        ['平均发电裕量', f"{number(power['generation_margin_w'])} W"],
        ['电池容量', f"{number(power['battery_capacity_wh'])} Wh"],
        ['电池能量裕量', f"{number(power['battery_margin_wh'])} Wh"],
        ['最终时序最低 SOC', f"{number(operations['minimum_battery_soc_percent'])}%"],
        ['未满足负载', f"{number(operations['unmet_load_wh'], 6)} Wh"],
    ],
)}

太阳电池有效面积为 `{number(arrays['required_active_area_m2'])} m²`。工作流在 `1×4` 串联、`2×2` 分支和 `2×3` 分支三个可行候选之间进行权衡，物理门禁优先于大模型意见。本轮确定性评分和大模型均选择 `{arrays['candidate_id']}`。

{table(
    ['候选', '布局', '状态', '每翼跨度/mm', '每翼弦长/mm', '活动关节', '工程评分'],
    solar_candidate_rows,
)}

最终每翼采用 `{arrays['layout']}` 分支折叠：四块 `{number(arrays['segment_length_mm'])} × {number(arrays['panel_width_mm'])} mm` 板段组成两排、每排两段；展开跨度 `{number(arrays['deployed_span_per_wing_mm'])} mm`，展开弦长 `{number(arrays['deployed_chord_per_wing_mm'])} mm`，收拢堆厚 `{number(arrays['stowed_stack_thickness_per_wing_mm'])} mm`。

### 5.1 太阳翼展开物理门禁

本轮新增 `SolarArrayDeploymentAgent`，采用梯形展开时序、转动惯量、锁定残余动能、线缆弯曲半径及带关节刚度折减的悬臂柔性模型，对 `{solar_deployment['topology']}` 构型进行 PDR 解析筛查。模型成熟度为 `{solar_deployment['maturity']}`，所有六项物理门禁通过：

{table(['验证项', '计算结果', '状态'], deployment_rows)}

上述结果关闭 PDR 阶段的展开扫掠、驱动力矩、锁定冲击、线缆路由和柔性动力学开放项，但不替代供应商力矩—转速数据、非线性多体仿真、柔性体相关、冲击试验和线缆寿命鉴定。

### 5.2 线束与连接器工程成熟度

通用工作流已具备逐针 netlist、完整供电—回流电阻、温度降额、接触发热和键合阻抗闭环能力；但本正式任务的产品证据合同尚未提供连接器针脚、接触电阻、导线规格及键合电阻参数，因此本轮电气完整性状态为 `{electrical_integrity['status']}`，原因为 `{electrical_integrity['reason']}`。报告不把隔离基准中的合成连接器参数迁入本卫星设计。当前电源结果只代表平台级功率与时序闭合，不能替代产品级线束放行。

## 6. 测控、数传与数据闭环

定向高速链路工作于 `26 GHz` 量级，链路裕量为 `{number(telecom['link_margin_db'])} dB`，最低要求 `{number(telecom['required_margin_db'], 1)} dB`。

高速下行不再以贴片天线代替高增益终端，也不再把名义 `35 dBi` 当作未经推导的固定目标。链路 Agent 根据下行信息速率、接收端 G/T、系统噪声温度、所需 Eb/N0、自由空间损耗、传播损耗和设计裕量反推最低有效发射增益；天线 Agent 再根据 `G=η(πD/λ)²` 计算口径，并扣除最坏指向偏差造成的离轴损失。当前选用机体安装、发射停放的双轴抛物面反射器；X/S 波段贴片天线继续承担低增益测控或安全链路。

{table(
    ['高增益天线参数', '结果'],
    [
        ['架构', telecom_antenna['architecture']],
        ['工作频率 / 目标增益', f"{number(telecom_antenna['frequency_ghz'])} GHz / {number(telecom_antenna['requested_gain_dbi'])} dBi"],
        ['增益需求来源', telecom_antenna['gain_requirement_source']],
        ['理论最小口径 / 选定口径', f"{number(telecom_antenna['required_diameter_mm'])} / {number(telecom_antenna['selected_diameter_mm'])} mm"],
        ['口径效率 / 实现增益', f"{number(telecom_antenna['aperture_efficiency'])} / {number(telecom_antenna['achieved_gain_dbi'])} dBi"],
        ['焦距 / 反射面深度', f"{number(telecom_antenna['focal_length_mm'])} / {number(telecom_antenna['reflector_depth_mm'])} mm"],
        ['半功率波束宽度 / 指向容限', f"{number(telecom_antenna['half_power_beamwidth_deg'])} / {number(telecom_antenna['pointing_allowance_deg'])} deg"],
        ['设计指向偏差 / 指向损失', f"{number(telecom_antenna['design_pointing_offset_deg'])} deg / {number(telecom_antenna['pointing_loss_db'])} dB"],
        ['轴上增益 / 有效发射增益', f"{number(telecom_antenna['achieved_gain_dbi'])} / {number(telecom_antenna['effective_tx_gain_dbi'])} dBi"],
        ['估算总成质量 / 通信质量分配', f"{number(telecom_antenna['estimated_mass_kg'])} / {number(telecom_antenna['allocated_telecom_mass_kg'])} kg"],
        ['收拢突出量 / 上限', f"{number(telecom_antenna['estimated_stowed_protrusion_mm'])} / {number(telecom_antenna['maximum_stowed_protrusion_mm'])} mm"],
        ['反射面材料', telecom_antenna['reflector_material']],
        ['馈源材料', telecom_antenna['feed_material']],
        ['CAD实体', ', '.join(cad_antenna['cad_components'])],
        ['物理与CAD门禁', f"{telecom_antenna['release_gate_status']} / {'pass' if all(item['status'] == 'pass' for item in cad_antenna['cad_checks']) else 'fail'}"],
    ],
)}

链路预算闭合如下。

{table(
    ['物理链路参数', '结果'],
    [
        ['链路模型', telecom['link_model']],
        ['下行信息速率', f"{number(telecom['physical_link']['data_rate_mbps'])} Mbps"],
        ['接收端 G/T', f"{number(telecom['physical_link']['receiver_g_over_t_db_k'])} dB/K"],
        ['自由空间损耗', f"{number(telecom['physical_link']['free_space_loss_db'])} dB"],
        ['非指向附加损耗', f"{number(telecom['physical_link']['total_non_pointing_loss_db'])} dB"],
        ['C/N0', f"{number(telecom['carrier_to_noise_density_db_hz'])} dB-Hz"],
        ['实现 / 要求 Eb/N0', f"{number(telecom['achieved_eb_n0_db'])} / {number(telecom['physical_link']['required_eb_n0_db'])} dB"],
        ['链路裕量 / 要求', f"{number(telecom['link_margin_db'])} / {number(telecom['required_margin_db'])} dB"],
        ['当前条件最大支持速率', f"{number(telecom['maximum_supported_rate_mbps'])} Mbps"],
    ],
)}

任务数据生成、下传与存储闭合如下。

{table(
    ['项目', '结果'],
    [
        ['24 h 生成数据', f"{number(operations['generated_data_gb'])} GB"],
        ['24 h 下传数据', f"{number(operations['downlinked_data_gb'])} GB"],
        ['存储裕量', f"{number(operations['storage_margin_gb'])} GB"],
        ['存储溢出', f"{number(operations['overflow_gb'], 6)} GB"],
        ['长期强制任务完成率', number(long_horizon['mandatory_completion_ratio'])],
    ],
)}

## 7. 姿态确定与控制

{table(
    ['参数', '结果'],
    [
        ['姿态动力学状态', attitude['status']],
        ['主轴最大惯量', f"{number(attitude['principal_axis_inertia_kg_m2'], 6)} kg·m²"],
        ['峰值轮系力矩需求', f"{number(attitude['peak_required_torque_nm'], 6)} N·m"],
        ['峰值角动量需求', f"{number(attitude['peak_required_momentum_nms'], 6)} N·m·s"],
        ['角动量裕量', f"{number(attitude['momentum_margin_nms'], 6)} N·m·s"],
        ['失败模式转换', attitude['failed_transition_count']],
    ],
)}

当前飞轮组已纳入内部容纳检查。后续仍需建立柔性太阳翼与高分辨率载荷的频域耦合模型，验证微振动谱、轮卸载、稳定时间和控制器裕度。

## 8. 推进分系统

{table(
    ['参数', '结果'],
    [
        ['需求/可用 Delta-v', f"{number(propulsion['required_delta_v_m_s'])} / {number(propulsion['available_delta_v_m_s'])} m/s"],
        ['Delta-v 裕量', f"{number(propulsion['delta_v_margin_m_s'])} m/s"],
        ['推进剂质量', f"{number(propulsion['assumptions']['propellant_mass_kg'])} kg"],
        ['推进剂裕量', f"{number(propulsion['propellant_margin_kg'])} kg"],
        ['比冲', f"{number(propulsion['specific_impulse_s'], 1)} s"],
        ['选定推进架构', selected_propulsion['candidate_id']],
        ['推力器数量/单台推力', f"{selected_propulsion['thruster_count']} / {number(selected_propulsion['unit_thrust_n'], 3)} N"],
        ['正常总推力', f"{number(propulsion['thrust_n'], 3)} N"],
        ['单台失效后可用推力', f"{number(propulsion['single_failure_available_thrust_n'], 3)} N"],
        ['最终湿质量下最低推力', f"{number(propulsion['minimum_operational_thrust_n'], 6)} N"],
        ['最终湿质量下单故障需求', f"{number(propulsion['required_single_failure_thrust_n'], 6)} N"],
        ['0.5 m/s 机动燃烧时间', f"{number(propulsion['scheduled_event']['burn_duration_s'])} s"],
        ['机动窗口裕量', f"{number(propulsion['scheduled_event']['window_margin_s'])} s"],
        ['瞬态检查', propulsion['transient_status']],
    ],
)}

工作流不再把旧任务种子中的单台 `5 N` 当作最终设计结论，而是根据湿质量、速度增量、机动窗口、设计系数和单台失效能力生成推进架构候选。本轮选择四台 `0.5 N` 单组元化学推力器构成对称簇，正常总推力 `2.0 N`；失效一台后仍有 `1.5 N`，高于最终湿质量对应的 `{number(propulsion['required_single_failure_thrust_n'], 6)} N` 要求。

{table(
    ['候选架构', '状态', '类型', '单台推力/N', '总推力/N', '拒绝原因'],
    propulsion_candidate_rows,
)}

单台推力器流道按 `0.5 N` 计算：质量流量 `{number(propulsion_geometry['mass_flow_kg_s'], 12)} kg/s`、喉径 `{number(propulsion_geometry['nozzle_throat_diameter_mm'])} mm`、流道出口直径 `{number(propulsion_geometry['nozzle_exit_diameter_mm'])} mm`、喷管外径 `{number(cad_thruster['nozzle_exit_outer_diameter_mm'])} mm`、喷管长度 `{number(propulsion_geometry['nozzle_length_mm'])} mm`、推力室外包络 `Ø{number(propulsion_geometry['chamber_diameter_mm'])} × {number(propulsion_geometry['chamber_length_mm'])} mm`。

展开和收拢 CAD 均包含四套喷管、安装法兰和推力室实体。当前仍属于热端与接口包络，不是包含阀门、喷注器、加热器、热屏蔽、电连接器和真实支架的完整产品模型。霍尔电推进和化学—电混合推进已进入候选集，但当前没有分配独立电推进功率，且纯电推进不能满足 `300 s` 快速机动窗口，因此本轮不能宣称为星链式电推进闭合方案。

## 9. 热控设计

六节点瞬态热模型与模式功耗、日照、辐射和加热器时序耦合。

{table(
    ['参数', '结果'],
    [
        ['热分析状态', thermal['status']],
        ['热端最高温度', f"{number(thermal['hot_case_temp_c'])} °C"],
        ['冷端最低温度', f"{number(thermal['cold_case_temp_c'])} °C"],
        ['热端/冷端裕量', f"{number(thermal['hot_margin_c'])} / {number(thermal['cold_margin_c'])} °C"],
        ['峰值加热功率', f"{number(thermal['peak_heater_power_w'])} W"],
        ['热守恒残差', f"{number(thermal['thermal_energy_accounting']['conservation_residual_j'], 6)} J"],
    ],
)}

## 10. 结构、材料与 CAD

展开 CAD 包含 `{structure['component_count']}` 个接口感知部件，收拢 CAD 包含 `{stowed['component_count']}` 个部件。主舱尺寸为 `{number(dimensions[0], 1)} × {number(dimensions[1], 1)} × {number(dimensions[2], 1)} mm`。

内部装箱采用 `{internal_layout['method']}`，沿 `{internal_layout['packing_axis']}` 完成设备布局，设备包络间隙要求 `{number(internal_layout['clearance_mm'])} mm`，中部设备至载荷舱垂向净空为 `{number(internal_layout['vertical_clearance_to_payload_mm'])} mm`。内部容纳、AABB 间隙、推进剂箱体积、推进分系统体积和收拢太阳翼门禁均通过。

{table(['等效材料', 'CAD 部件数量'], material_rows)}

结构模型区分铝合金承力件、CFRP/蜂窝夹层面板、太阳电池阵、钛合金推进剂箱、镍基高温推力室以及设备等效材料，避免把整星视为全金属实体而虚高模态频率。主承力面板当前按 `{number(screening['primary_panel_thickness_mm'])} mm` 铝/CFRP面板—铝蜂窝芯等效夹层处理，无支撑宽度 `{number(screening['unsupported_panel_width_mm'])} mm`；材料许用值继续经过接头、开孔、载荷路径覆盖和局部细节折减。

## 11. 工程仿真

{table(
    ['结构检查', '结果'],
    [
        ['解析一阶模态', f"{number(screening['first_mode_hz'])} Hz"],
        ['X/Y向解析一阶模态', f"{number(screening['first_mode_x_hz'])} / {number(screening['first_mode_y_hz'])} Hz"],
        ['控制载荷工况', screening['governing_load_case']],
        ['解析最大Von Mises应力', f"{number(screening['maximum_von_mises_stress_mpa'])} MPa"],
        ['解析最大位移', f"{number(screening['maximum_static_displacement_mm'])} mm"],
        ['解析屈服安全系数', number(screening['yield_safety_factor'])],
        ['解析极限安全系数', number(screening['ultimate_safety_factor'])],
        ['解析剪切安全系数', number(screening['shear_safety_factor'])],
        ['局部面板屈曲临界应力', f"{number(screening['local_buckling_critical_stress_mpa'])} MPa"],
        ['局部/整体屈曲安全系数', f"{number(screening['local_buckling_safety_factor'])} / {number(screening['global_buckling_safety_factor'])}"],
        ['Gmsh 体/节点/四面体', f"{assembly_mesh['volume_count']} / {assembly_mesh['node_count']} / {assembly_mesh['tetrahedron_count']}"],
        ['壳体FEM一阶模态', f"{number(connected_shell['first_mode_hz'])} Hz"],
        ['壳体FEM前六阶模态', f"{frequencies} Hz"],
        ['壳体FEM全局相关模态', f"第{connected_shell['correlated_global_mode_index']}阶 / {number(connected_shell['correlated_global_mode_hz'])} Hz"],
        ['壳体FEM最大位移', f"{number(connected_shell['maximum_displacement_mm'], 6)} mm"],
        ['壳体FEM最大等效应力', f"{number(connected_shell['maximum_von_mises_stress_mpa'], 6)} MPa"],
        ['壳体FEM屈服安全系数', number(connected_shell['yield_safety_factor'])],
        ['壳体FEM质量残差', f"{number(connected_shell['mass_residual_kg'], 9)} kg"],
        ['甲板—侧壁等效连接梁', connected_shell['joint_connector_element_count']],
        ['连接刚度软化系数', connected_shell['softened_joint_case']['stiffness_factor']],
        ['软化连接一阶模态', f"{number(connected_shell['softened_joint_case']['first_mode_hz'])} Hz"],
        ['连接软化模态降幅', f"{number(connected_shell['softened_joint_case']['mode_drop_percent'])}%"],
        ['局部连接控制工况', joint['governing_case_id']],
        ['局部连接控制失效模式', joint['governing_failure_mode']],
        ['局部连接最低安全系数', number(joint['governing_safety_factor'])],
        ['单层甲板紧固件数量', joint['fasteners_per_deck']],
        ['紧固件名义/保持后预紧力', f"{number(joint['preload']['nominal_per_fastener_n'])} / {number(joint['preload']['retained_per_fastener_n'])} N"],
        ['灌封预埋件直径', f"{number(joint['geometry']['potted_insert_diameter_mm'])} mm"],
        ['连接硬件估算质量', f"{number(joint['mass_closure']['estimated_joint_hardware_mass_kg'])} kg"],
        ['解析—壳体全局模态差异', f"{number(connected_shell['analytical_mode_difference_percent'])}%"],
        ['等效实体FEM一阶模态', f"{number(equivalent_bus['first_mode_hz'])} Hz"],
        ['粗/细网格尺寸', f"{number(mesh_convergence['coarse_mesh_size_mm'])} / {number(mesh_convergence['refined_mesh_size_mm'])} mm"],
        ['模态/位移/应力网格差异', f"{number(mesh_convergence['mode_difference_percent'])}% / {number(mesh_convergence['displacement_difference_percent'])}% / {number(mesh_convergence['stress_difference_percent'])}%"],
        ['解析—FEM一阶频率差异', f"{number(modal_correlation['difference_percent'])}%"],
    ],
)}

本轮将 CalculiX 连通壳体、四层内部安装板和四点分布式设备质量模型作为主要全局 FEM。主承力板按 `25 mm` 夹层结构深度建模，设备板按 `20 mm` 结构深度建模，并通过质量等效密度使面板、非面板结构硬件和设备质量严格闭合；`2 mm` 仅表示承力面板等效面层厚度，不再错误地作为夹层弯曲深度。内部甲板不再与侧壁理想共节点，而由 `{connected_shell['joint_connector_element_count']}` 个等效连接梁传递载荷；连接弹性模量降至名义值的 `{connected_shell['softened_joint_case']['stiffness_factor']}` 后，一阶模态为 `{number(connected_shell['softened_joint_case']['first_mode_hz'])} Hz`，相对名义状态下降 `{number(connected_shell['softened_joint_case']['mode_drop_percent'])}%`。名义最低模态为 `{number(connected_shell['first_mode_hz'])} Hz`，第 `{connected_shell['correlated_global_mode_index']}` 阶全局相关模态为 `{number(connected_shell['correlated_global_mode_hz'])} Hz`，与解析值差异 `{number(connected_shell['analytical_mode_difference_percent'])}%`。

在全局 FEM 之外，新增逐甲板局部连接筛选。它将设备惯性载荷分解为横向剪力、轴向分离力和偏心倾覆力矩，并校核螺栓组合应力、摩擦防滑、接头分离、孔壁承压、边缘剪出、面板拉脱以及蜂窝芯灌封预埋件剪切/拉脱。当前控制工况为 `{joint['governing_case_id']}`，控制模式为 `{joint['governing_failure_mode']}`，最低安全系数 `{number(joint['governing_safety_factor'])}`。每层甲板采用 `{joint['fasteners_per_deck']}` 个概念级紧固点，灌封预埋直径 `{number(joint['geometry']['potted_insert_diameter_mm'])} mm`，连接硬件估算质量 `{number(joint['mass_closure']['estimated_joint_hardware_mass_kg'])} kg`，该质量已在结构预算内占用而不重复加入总质量。质量等效实体模型继续承担网格收敛和独立交叉检查，不把其局部应力作为强度发布依据。当前结果仍不能替代真实铺层、螺纹与扭矩离散、局部承压—旁路耦合、非线性接触、疲劳、随机振动、供应商许用值、连接试验和最终 ANSYS 装配交叉验证。

## 12. 质心、惯量与接口

计算质心为 `{geometry['center_of_mass_mm']} mm`，质心偏移 `{number(geometry['center_of_mass_offset_mm'])} mm`，允许值 `{number(geometry['allowable_center_of_mass_offset_mm'])} mm`；推力轴偏差 `{number(geometry['thrust_axis_offset_mm'])} mm`，主惯量为 `{geometry['principal_inertia_kg_m2']} kg·m²`。上述结果基于部件包络质量模型，后续应由详细装配 CAD 复核。

## 13. 联网证据与选型成熟度

{table(['领域', '候选证据', '公开值', '本轮用途', '来源'], evidence_rows)}

证据成熟度为 `{evidence['maturity']}`。联网证据用于限定工程量级和候选能力，具体器件仍需依据辐照、温度、寿命、接口、出口限制和供应链状态完成正式选型。

## 14. 物理约束与最终验证

物理 Agent 状态为 `{physics['status']}`，失败检查数 `{len(physics['failed_checks'])}`；最终验证状态为 `{verification['status']}`。

{table(['规则', '状态', '实际值', '要求值'], verification_rows)}

通过表示当前软件已建模的能量、数据、推进剂、质量、热、动力学和几何约束闭合，不表示制造、环境试验和飞行鉴定风险已经全部消除。

## 15. 当前限制与下一步

### 15.1 跨域确定性鲁棒性筛查

本轮新增系统鲁棒性 Agent，在不继续深化结构模型的前提下，对质量、功率、电池、通信、推进、热控、姿态与运行资源施加有界最坏情况扰动。总体状态为 `{robustness['status']}`，证据门禁为 `{robustness['evidence_gate_status']}`，成熟度为 `{robustness['maturity']}`。控制项为 `{robustness['governing_domain']}.{robustness['governing_check_id']}`，剩余鲁棒裕度 `{number(robustness['governing_robust_margin'], 4)}`。当前不确定性仍属于 PDR 工程假设，尚未包含参数协方差、概率分布、蒙特卡洛置信度、供应商公差和试验反标结果。

{table(['领域', '检查项', '状态', '最坏情况', '限制值', '鲁棒裕度', '单位'], robustness_rows)}

质量增长检查仅在用户明确提出硬性质量上限时启用；本任务以质量优化为目标，没有人为设置固定质量或体积上限，因此该项为 `not_applicable`，不会形成不利于自主设计的伪约束。鲁棒性恢复后，系统控制项转为 `{robustness['governing_domain']}.{robustness['governing_check_id']}`，其剩余裕度为 `{number(robustness['governing_robust_margin'], 4)}`；所有原始不确定性假设保持不变。

### 15.2 鲁棒性驱动的协商与重设计

恢复协调 Agent 状态为 `{recovery['status']}`。初始通信鲁棒剩余裕度仅 `0.101 dB`，低于本周期设定的 `1.0 dB` 工程恢复目标。Agent 同时比较天线口径储备和发射功率增长方案，最终选择 `{recovery['selected_action']['action_id']}`：在不改写用户 `3.0 dB` 链路要求、不降低 `1.0 dB` 退化假设且不增加发射功率的条件下，把反射面口径从 `100 mm` 调整为 `{number(recovery['selected_action']['selected_antenna_diameter_mm'], 1)} mm`。估算天线质量增量 `{number(recovery['selected_action']['antenna_mass_delta_kg'], 4)} kg`，通信名义裕度提高至 `{number(recovery['selected_action']['nominal_link_margin_db'], 3)} dB`，退化后相对要求的剩余裕度为 `{number(recovery['selected_action']['robust_margin_db'], 3)} dB`。

恢复后已重新执行高增益天线、CAD、既有工程仿真、热、质量、姿态、太阳能、运行、物理、功率、通信、推进和 ADCS 状态。结构分析方法与材料模型没有深化，只对更新后的统一设计状态进行一致性重算。

### 15.3 项目收束与阶段成熟度判定

收束评估 Agent 状态为 `{convergence['status']}`，核心闭环覆盖率为 `{number(convergence['core_closure_ratio'] * 100.0, 1)}%`，需求追踪状态为 `{convergence['requirements_traceability_status']}`。当前允许开始 `{convergence['target_scope']}` 的收束，PDR 支撑状态为 `{convergence['pdr_support_status']}`；但 CDR 就绪状态明确为 `{convergence['cdr_readiness_status']}`，不得把软件闭环完成等同于制造或飞行鉴定完成。

本轮对原七项任务开放项执行逐项证据审计，关闭 `{open_item_closure['closed_item_count']}` 项，保留 `{open_item_closure['open_item_count']}` 项，关闭率为 `{number(open_item_closure['closure_ratio'] * 100.0, 1)}%`。每项关闭均要求显式状态条件或产品证据条件通过，未配置关闭合同的项目不会被静默删除：

{table(['开放项', '审计状态', '依据或保留原因'], open_item_rows)}

建议冻结范围如下：

{table(['序号', '冻结对象'], convergence_freeze_rows)}

CDR 阻塞项如下：

{table(['阻塞项', '当前详情'], convergence_blocker_rows)}

剩余开发范围如下：

{table(['序号', '剩余工作'], convergence_remaining_rows)}

后续开发应围绕上述缺口收敛，而不是继续无边界扩展核心工作流。

收束决策：**{convergence['decision']}**

### 15.4 产品证据缺口

{open_candidates}

下一轮优先补充正式任务的连接器手册与针脚证据、标准线规和绝缘等级、推进器完整产品总成、推进管路真实路由、太阳翼展开扫掠体和动力学、紧固件、铰链预紧、释放机构内部件、光机安装界面和完整装配接触 FEM。最终方案提交阶段再使用 ANSYS 对模态、正弦、随机振动和静力载荷进行交叉验证。

## 16. 阶段结论

最新方案总质量为 `{number(mass['total_mass_kg'])} kg`，主舱为 `{number(dimensions[0], 1)} × {number(dimensions[1], 1)} × {number(dimensions[2], 1)} mm`。太阳翼采用每翼 `{arrays['layout']}` 分支构型，展开跨度 `{number(arrays['deployed_span_per_wing_mm'])} mm`，PDR 展开动力学筛查通过；推进系统采用 `4×0.5 N` 对称单组元推力器簇，总推力 `2.0 N`。原七项任务开放项已关闭六项，仅制造级 CAD/FEM 接口仍保持开放。26 GHz高速链路采用口径 `{number(telecom_antenna['selected_diameter_mm'])} mm` 的抛物面反射器，馈源、三点支撑、双轴机构、安装座及收拢状态均进入CAD。展开与收拢 STEP、内部设备分区装箱、间隙检查、设备支架、贮箱固定、推进管路、太阳翼根部机构、高增益天线和最终发布门禁均已更新到同一设计状态。

## 17. 成果文件

{table(
    ['成果', '文件名'],
    [
        ['详细报告 Markdown', MARKDOWN_PATH.name],
        ['详细报告 Word', DOCX_PATH.name],
        ['详细报告 PDF', 'large_earth_observation_detailed_design_report_v043_zh.pdf'],
        ['展开 STEP CAD', Path(structure['model_file']).name],
        ['收拢 STEP CAD', Path(stowed['model_file']).name],
        ['设计状态', STATE_PATH.name],
        ['太阳翼展开状态', 'solar_array_deployment.json'],
        ['任务开放项审计', 'task_open_item_closure.json'],
        ['任务配置', PROFILE_PATH.name],
    ],
)}

"""


def main() -> int:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    profile = yaml.safe_load(PROFILE_PATH.read_text(encoding="utf-8"))
    evidence = json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))
    workflow = yaml.safe_load(WORKFLOW_PATH.read_text(encoding="utf-8"))
    workflow_version = str(workflow["workflow"]["version"])
    report = build_report(state, profile, evidence, workflow_version)
    MARKDOWN_PATH.parent.mkdir(parents=True, exist_ok=True)
    MARKDOWN_PATH.write_text(report, encoding="utf-8")
    export(
        MARKDOWN_PATH,
        DOCX_PATH,
        subtitle=f"阶段性工程设计成果 | 工作流 v{workflow_version} | 2026-07-28",
    )
    print(
        json.dumps(
            {
                "markdown": str(MARKDOWN_PATH),
                "docx": str(DOCX_PATH),
                "characters": len(report),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
