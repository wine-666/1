# 时序驱动平台再定容

## 目标

`OperationalPlatformResizingAgent` 解决初始任务种子与真实运行需求脱节的问题。它不使用 CubeSat、
12U、固定质量上限或固定体积上限，而是在载荷模式和 24 小时时序闭合后重新确定平台能源与物理尺度。

## 工作流位置

```text
payload_modes
  -> platform_resizing
  -> structure_cad
  -> engineering_simulation
```

再定容结果写入 `outputs/state/platform_resizing.json`，并刷新共享状态中的跨域耦合结果。CAD、质心、
惯量、工程仿真和报告均读取刷新后的状态。

## 计算内容

1. 汇总逐模式负载、加热器负载和任务时序能量。
2. 结合食段、充放电效率、寿命末期衰减、姿态入射与跟踪效率计算太阳翼额定功率。
3. 使用最大连续能量回撤而非全天累计能量范围计算电池容量。
4. 更新功率系统质量、太阳翼面积、推进剂质量和设备体积。
5. 调用 `MassVolumeSizingEvaluator` 重新闭合湿质量、内部体积和主舱尺寸。
6. 重放时序并检查未满足负载、最低 SOC 和能源种子上界。

## CAD 与发布门禁

太阳翼按最大翼宽和最大单段长度拆分为双侧多段折叠板，并输出段数、段长、展开长度和收拢堆厚度。
大型任务启用 `internal_component_containment`，要求关键内部设备包络位于主舱边界内。

化学主推力器读取 `budgets.propulsion.thrust_n` 和 `specific_impulse_s`，建立喷管、法兰与推力室
包络。可通过 `platform.physical_assumptions.propulsion_geometry` 显式覆盖尺寸，但仍必须通过推力
缩放、喷管长径比和出口/喉部膨胀比门禁。

发布门禁包括：

- `time_domain_power_replay`
- `battery_soc_replay`
- `array_not_larger_than_seed`
- `internal_component_containment`
- `operational_platform_resizing_gate`

## 大型对地观测回归

| 项目 | 旧阶段结果 | 当前结果 |
|---|---:|---:|
| 总质量 | 344.822 kg | 285.875 kg |
| 主舱 | 1150 × 950 × 1350 mm | 1100 × 900 × 1250 mm |
| 太阳翼功率 | 3200 W | 1250 W |
| 电池容量 | 3000 Wh | 400 Wh |
| 有效太阳翼面积 | 16 m² | 6.25 m² |
| 每翼展开长度 | 约 16 m | 约 3.882 m，三段折叠 |

主舱略缩小来自能源系统和推进剂质量闭环后的真实减小，不是恢复了小卫星体积约束。关键内部设备已
通过包含门禁。

## 当前限制

- 尚无真实三维自动装箱优化。
- 尚无部件间碰撞、线缆弯曲半径和维护空间检查。
- 尚无收拢状态独立 STEP。
- 尚无铰链、释放机构和预紧连接详细模型。
- 完整 STEP 当前只做可网格化检查；结构求解仍使用质量等效主舱。
- 最终方案仍需完整装配接触 FEM 和 ANSYS 交叉验证。
