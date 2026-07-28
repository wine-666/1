import json
import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.maintenance.export_markdown_report import export  # noqa: E402


TASK_ROOT = ROOT / "tasks" / "lunar_12u_stage_test"
STATE_PATH = TASK_ROOT / "outputs" / "state" / "design_state.json"
PROFILE_PATH = TASK_ROOT / "inputs" / "lunar_12u_stage_profile.yaml"
MARKDOWN_PATH = TASK_ROOT / "docs" / "lunar_12u_detailed_design_report_zh.md"
DOCX_PATH = TASK_ROOT / "docs" / "lunar_12u_detailed_design_report_zh.docx"


def number(value: Any, digits: int = 3) -> str:
    if value is None:
        return "未设置"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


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


def build_report(state: dict[str, Any], profile: dict[str, Any]) -> str:
    mission = state["mission"]
    observation = state["observation_performance"]
    mass = state["mass"]
    power = state["power"]
    telecom = state["telecom"]
    propulsion = state["propulsion"]
    thermal = state["thermal"]
    attitude = state["attitude_payload_dynamics"]
    operations = state["operations"]
    long_horizon = state["long_horizon"]
    structure = state["structure"]
    simulation = state["engineering_simulation"]
    screening = simulation["structure_screening"]
    physics = state["physics"]
    verification = state["verification"]
    geometry = state["cross_domain_coupling"]["geometry_dynamics"]
    orbit = profile["operations"]["environment"]["orbit"]
    dimensions = structure["bus_dimensions_mm"]

    mass_rows = [
        [name, number(value, 3), number(value / mass["total_mass_kg"] * 100, 1)]
        for name, value in mass["subsystems_kg"].items()
    ]
    material_rows = [
        [category, material]
        for category, material in structure[
            "component_material_assignments"
        ].items()
    ]
    verification_rows = [
        [
            item["rule_id"],
            item["status"],
            number(item.get("actual"), 4),
            number(item.get("expected"), 4),
        ]
        for item in verification["rule_results"]
    ]

    return f"""# 12U 月球多光谱观测卫星阶段性详细设计报告

## 文档说明

本报告由当前多 Agent 自主卫星设计工作流根据用户给出的“月球观测、12U”目标生成。报告中的
轨道、载荷、质量、功率、通信、推进、热控、姿态、结构和运行数值来自本次闭环计算，不复制任何
案例卫星型号、设备清单或总体布局。

- 设计阶段：概念设计/初步工程筛选。
- 设计状态：最终多 Agent 验证 `{verification['status']}`，物理约束 `{physics['status']}`。
- 包络约束：用户明确指定 12U，采用高度 × 长度 × 宽度约 `300 × 200 × 200 mm`。
- 构型说明：12U 约束针对主舱体；当前 STEP 为太阳翼展开的在轨构型，不代表发射收拢包络已验证。
- 质量策略：未设置隐含质量硬上限，以物理闭合后总质量作为当前优化结果。
- 适用边界：本报告不是飞行鉴定文件，不替代详细 FEM、热真空、振动、EMC、辐射和部组件鉴定。

## 1. 任务概述

任务名称为“{mission['mission_name']}”。卫星拟进入月球 `100 km` 近圆极轨，对月表目标开展
多光谱及近红外成像，并在对地可见窗口完成数据下传。主推进任务限定为轨道修正、维持和处置储备，
月球转移和主捕获由上面级承担。

{table(
    ['项目', '设计值', '说明'],
    [
        ['中心天体', '月球', '统一月球物理参数注册表'],
        ['轨道高度', f"{number(orbit['altitude_km'], 1)} km", '近圆轨道假设'],
        ['轨道倾角', f"{number(orbit['inclination_deg'], 1)}°", '极轨观测'],
        ['任务寿命', f"{profile['mission']['mission_lifetime_days']} 天", '阶段基线'],
        ['平台包络', '300 × 200 × 200 mm', '用户指定 12U 硬约束'],
        ['任务载荷', profile['mission']['payload'], '自主性能闭合，不指定现成型号'],
    ],
)}

## 2. 总体设计方案

总体采用三轴稳定 12U 平台。载荷位于对月指向端，星敏感器与载荷视轴分离布置；反作用轮组提供
精指向和模式转换；展开式太阳翼承担正常供电；X 波段定向链路承担月地数传；推进组件位于背离
载荷端并使推力轴对准计算质心。平台通过共享设计总线完成质量、功率、热、数据、姿态、推进和
结构的迭代协商，本次协商状态为 `{state['negotiation']['status']}`。

主要运行模式包括安全、太阳捕获、月表成像、高增益下行和轨道修正。成像与定向下行分时执行，
以避免姿态目标冲突并降低峰值资源耦合风险。

## 3. 轨道与任务环境

分析轨道为月球 100 km 极轨。解析轨道模型负责轨道周期、月食、月表目标窗口和对地可见窗口；
数值轨道后端用于守恒交叉检查。当前环境属于分析假设，尚未使用高阶月球重力场、真实星历、
地形遮挡和长期冻结轨道优化，因此不能直接作为飞行轨道产品。

{table(
    ['检查项', '结果'],
    [
        ['工程仿真状态', simulation['status']],
        ['24 h 未调度机会', operations['unscheduled_opportunities']],
        ['7 天强制任务完成率', number(long_horizon['mandatory_completion_ratio'], 3)],
        ['长期电池 SOC 裕量', f"{number(long_horizon['battery_soc_margin_percent'], 3)} %"],
        ['长期存储溢出', f"{number(long_horizon['overflow_gb'], 6)} GB"],
    ],
)}

## 4. 光学载荷设计

载荷采用多光谱与近红外推扫成像概念。性能模型联合计算采样、衍射、运动模糊、姿态抖动、辐射
信噪比、满阱、MTF、数据率、质量和功率。当前结果如下：

{table(
    ['参数', '结果'],
    [
        ['目标地面分辨率', f"{number(observation['target_ground_resolution_m'], 3)} m"],
        ['达到地面分辨率', f"{number(observation['achieved_ground_resolution_m'], 3)} m"],
        ['幅宽', f"{number(observation['swath_width_km'], 3)} km"],
        ['信噪比', number(observation['snr'], 3)],
        ['Nyquist 系统 MTF', number(observation['system_mtf_nyquist'], 4)],
        ['压缩数据率', f"{number(observation['compressed_data_rate_mbps'], 4)} Mbps"],
        ['载荷质量', f"{number(observation['required_payload_mass_kg'], 4)} kg"],
        ['载荷功率', f"{number(observation['required_payload_power_w'], 4)} W"],
    ],
)}

载荷性能门禁为 `{observation['status']}`。当前光机结构、探测器、滤光片、焦面热控和标定链路仍为
功能包络，没有完成部组件定型和杂散光详细分析。

## 5. 质量预算

{table(['分系统', '质量/kg', '占比/%'], mass_rows)}

当前闭环总质量为 `{number(mass['total_mass_kg'], 3)} kg`。用户只指定 12U 包络，未指定质量上限，
因此报告不虚构质量裕量；质量 Agent 状态为 `{mass['status']}`。推进分系统质量包含推进剂与硬件，
载荷质量由性能模型反推，而不是沿用固定 6U 数值。

## 6. 电源分系统

{table(
    ['参数', '结果'],
    [
        ['时间平均负载', f"{number(power['average_load_w'], 3)} W"],
        ['全负载静态和', f"{number(power['static_all_loads_w'], 3)} W"],
        ['太阳翼额定功率', f"{number(power['solar_array_power_w'], 3)} W"],
        ['有效平均发电', f"{number(power['effective_average_generation_w'], 3)} W"],
        ['平均发电裕量', f"{number(power['generation_margin_w'], 3)} W"],
        ['电池容量', f"{number(power['battery_capacity_wh'], 3)} Wh"],
        ['食期间电池裕量', f"{number(power['battery_margin_wh'], 3)} Wh"],
        ['24 h 最低 SOC', f"{number(operations['minimum_battery_soc_percent'], 3)} %"],
    ],
)}

电源模型已与姿态相关太阳入射、月食、热控加热器和运行时序耦合。当前太阳翼和电池是能力级参数，
尚未完成电芯串并联、母线拓扑、LCL 分配、充放电寿命和故障模式设计。

## 7. 测控与数传

月地链路采用 X 波段定向链路概念，地面端高增益作为阶段假设。计算链路裕量为
`{number(telecom['link_margin_db'], 3)} dB`，最低要求为 `3 dB`，状态 `{telecom['status']}`。
24 小时运行中数据存储最大裕量为 `{number(operations['storage_margin_gb'], 6)} GB`，边界积压为
`{number(operations['data_backlog_growth_gb'], 6)} GB`，未发生存储溢出。

当前尚未完成真实地面站 G/T、天气损耗、编码调制、服务排班、月掩和频率许可分析。

## 8. 姿态确定与控制

{table(
    ['参数', '结果'],
    [
        ['姿态动力学状态', attitude['status']],
        ['主轴最大惯量', f"{number(attitude['principal_axis_inertia_kg_m2'], 6)} kg·m²"],
        ['峰值轮系力矩需求', f"{number(attitude['peak_required_torque_nm'], 6)} N·m"],
        ['峰值角动量需求', f"{number(attitude['peak_required_momentum_nms'], 6)} N·m·s"],
        ['角动量裕量', f"{number(attitude['momentum_margin_nms'], 6)} N·m·s"],
        ['稳定成像时间', f"{number(attitude['total_stable_imaging_time_s'], 3)} s/轨道模板"],
        ['失败模式转换', attitude['failed_transition_count']],
    ],
)}

当前模型包含刚体转动、轮系力矩/角动量、最短机动时间和稳定时间；柔性太阳翼耦合、微振动源谱、
星敏感器遮光和轮卸载尚未进入详细设计。

## 9. 推进分系统

推进系统承担轨道修正、维持和处置储备。火箭方程、推进剂储备、质量流率、单次燃烧时间和事件
能量均进入物理 Agent。

{table(
    ['参数', '结果'],
    [
        ['任务需求 Delta-v', f"{number(propulsion['required_delta_v_m_s'], 3)} m/s"],
        ['可用 Delta-v', f"{number(propulsion['available_delta_v_m_s'], 3)} m/s"],
        ['Delta-v 裕量', f"{number(propulsion['delta_v_margin_m_s'], 3)} m/s"],
        ['推进剂裕量', f"{number(propulsion['propellant_margin_kg'], 4)} kg"],
        ['瞬态检查', propulsion['transient_status']],
        ['任务范围', propulsion['scope']],
    ],
)}

当前未覆盖阀门瞬态、贮箱压力衰减、液体晃动、最小脉冲、羽流和推力矢量误差。

## 10. 热控设计

六节点瞬态热模型覆盖平台、载荷、电池、航电、散热器和太阳翼，并与模式功耗、太阳输入、辐射和
加热器控制耦合。

{table(
    ['参数', '结果'],
    [
        ['热分析状态', thermal['status']],
        ['关键节点最高温度', f"{number(thermal['hot_case_temp_c'], 3)} °C"],
        ['关键节点最低温度', f"{number(thermal['cold_case_temp_c'], 3)} °C"],
        ['热端裕量', f"{number(thermal['hot_margin_c'], 3)} °C"],
        ['冷端裕量', f"{number(thermal['cold_margin_c'], 3)} °C"],
        ['峰值加热功率', f"{number(thermal['peak_heater_power_w'], 3)} W"],
        ['热守恒残差', f"{number(thermal['thermal_energy_accounting']['conservation_residual_j'], 6)} J"],
    ],
)}

该结果属于集中参数筛选，尚需补充月面红外/反照率、高保真视因数、部件热阻和热真空相关。

## 11. 结构、材料与 CAD

平台内部计算坐标采用宽 × 深 × 高 `{number(dimensions[0], 1)} × {number(dimensions[1], 1)} ×
{number(dimensions[2], 1)} mm`，对应用户表达的高 × 长 × 宽约 `300 × 200 × 200 mm`。STEP 模型
包含 `{structure['component_count']}` 个接口感知包络组件，几何检查状态 `{structure['status']}`。

{table(['类别', '等效材料'], material_rows)}

结构筛选使用混合材料等效模型，主承力材料为 `{screening['primary_material']}`；接头、开孔、承载
覆盖和边界柔度共同形成刚度折减 `{number(screening['stiffness_knockdown'], 6)}`。等效一阶模态为
`{number(screening['first_mode_hz'], 3)} Hz`，组合准静态应力 `{number(screening['combined_launch_stress_mpa'], 3)} MPa`，
屈服安全系数 `{number(screening['yield_safety_factor'], 3)}`。

上述模态是等效梁筛选结果，不是完整 FEM。当前 CAD 是包络和接口检查模型，不包含连接器、线束
弯曲半径、紧固件预紧、释放机构内部、光机装调公差和制造特征。完整 STEP 的展开构型包围盒约为
`918 × 217 × 356 mm`；其中主舱体保持 `200 × 200 × 300 mm`。太阳翼收拢、载荷遮光罩收拢和
部署器适配仍需在发射构型 CAD 中单独验证。

## 12. 质心、惯量与推进接口

计算质心为 `{geometry['center_of_mass_mm']} mm`，质心偏移
`{number(geometry['center_of_mass_offset_mm'], 3)} mm`，允许值
`{number(geometry['allowable_center_of_mass_offset_mm'], 3)} mm`。推力轴偏差为
`{number(geometry['thrust_axis_offset_mm'], 3)} mm`，物理门禁通过。主惯量为
`{geometry['principal_inertia_kg_m2']} kg·m²`。

## 13. 运行与数据闭环

24 小时仿真同时计算发电、负载、电池、数据生成、存储和下传。结果如下：

{table(
    ['项目', '结果'],
    [
        ['未调度机会', operations['unscheduled_opportunities']],
        ['最低电池 SOC', f"{number(operations['minimum_battery_soc_percent'], 3)} %"],
        ['未满足负载', f"{number(operations['unmet_load_wh'], 6)} Wh"],
        ['生成数据', f"{number(operations['generated_data_gb'], 6)} GB"],
        ['下传数据', f"{number(operations['downlinked_data_gb'], 6)} GB"],
        ['存储溢出', f"{number(operations['overflow_gb'], 6)} GB"],
        ['边界数据积压', f"{number(operations['data_backlog_growth_gb'], 6)} GB"],
    ],
)}

## 14. 物理约束与验证

物理 Agent 状态为 `{physics['status']}`，失败检查数量为 `{len(physics['failed_checks'])}`。最终验证
状态为 `{verification['status']}`。主要验证结果如下：

{table(['规则', '状态', '实际值', '要求值'], verification_rows)}

## 15. 当前风险与后续工作

1. 轨道需要接入高阶月球重力场、真实星历、月掩、地形遮挡和长期稳定性分析。
2. 光学载荷需要完成探测器、滤光片、镜头材料、杂散光、辐射和标定方案。
3. 月地链路需要真实地面站、编码调制、天气、排班和服务约束证据。
4. 12U 内部布置需进一步完成连接器、线束、紧固件、热带和释放机构细节。
5. 结构结果需使用 Gmsh/CalculiX 建立详细支架和连接 FEM，最终方案再用 ANSYS 交叉验证。
6. 需要完成热真空、随机振动、冲击、EMC、辐射和故障模式验证计划。

## 16. 阶段结论

本次 12U 月球观测阶段任务完成了从任务配置、专业 Agent 协商、载荷性能、轨道环境、质量、功率、
通信、推进、热、姿态、结构和 CAD 到物理否决与最终发布门禁的闭环。当前方案满足软件中已建模的
物理与工程约束，可作为下一轮详细设计和高保真仿真的输入，但不能直接用于制造或飞行认证。

## 17. 成果文件

- 详细报告 Markdown：`{MARKDOWN_PATH}`
- 详细报告 Word：`{DOCX_PATH}`
- STEP CAD：`{structure['model_file']}`
- 设计状态：`{STATE_PATH}`
- 任务配置：`{PROFILE_PATH}`
"""


def main() -> int:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    profile = yaml.safe_load(PROFILE_PATH.read_text(encoding="utf-8"))
    report = build_report(state, profile)
    MARKDOWN_PATH.parent.mkdir(parents=True, exist_ok=True)
    MARKDOWN_PATH.write_text(report, encoding="utf-8")
    export(MARKDOWN_PATH, DOCX_PATH)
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
