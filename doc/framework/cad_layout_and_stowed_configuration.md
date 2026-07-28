# CAD 内部装箱与收拢构型

## 内部装箱

`ZonedInternalLayoutOptimizer` 使用主舱内尺寸、设备包络、载荷舱下边界和推力室上边界生成确定性
分区布局。大型平台优先采用：

1. 推力室上方布置电池层。
2. 电池上方布置航电层。
3. 中部以飞轮为中心，在横向或纵向两侧布置贮箱和推进控制模块。
4. 空间不足时将推进控制模块放到飞轮上方的独立层。
5. 中部设备与上部载荷舱保持任务配置声明的最小垂向净空。

当前碰撞模型使用轴对齐包络。核心设备必须满足 `internal_component_clearance_mm`，大型对地观测
任务当前使用 12 mm。结构支架、甲板和有意连接设备的管路不作为普通设备碰撞对处理。

## 收拢太阳翼

翼板段数取以下要求的最大值：

- 展开状态单段不超过 `maximum_segment_length_mm`。
- 收拢状态单段不超过主舱高度减去两端边缘裕量。

收拢模型将各段旋转到主舱侧壁并沿法向分层堆叠，包含电池片表面、折叠铰链、根部铰链销、双耳
支架、驱动器和压紧释放装置。输出文件与展开模型同目录，文件名增加 `_stowed`。

## 发布检查

- `optimized_internal_layout`
- `internal_component_clearance`
- `internal_component_containment`
- `stowed_panel_height_fit`
- `stowed_panel_width_fit`
- `stowed_configuration`
- `cad_internal_layout_gate`
- `cad_stowed_configuration_gate`

## 当前限制

- 未执行任意姿态实体碰撞和装配顺序规划。
- 未建模线缆弯曲半径、工具操作空间和热隔离间隙。
- 支架没有紧固件、预紧、接触和局部应力模型。
- 铰链与释放机构没有轴承、弹簧、锁止、火工品或冗余释放细节。
- 推进管路没有壁厚、接头、柔性段、压降、热应力和焊缝模型。
