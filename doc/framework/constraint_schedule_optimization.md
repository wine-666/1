# 约束优化任务调度

## 1. 目标

长期任务规划使用 `schedule_optimization.py` 中的 `ConstraintScheduleOptimizer`，在轨道可见窗口内
选择任务开始时间，使总任务价值最大，同时保证强制任务、截止期、活动互斥、姿态转换、能量和
数据存储约束。求解器使用项目 Python 3.11 中已有的 `scipy.optimize.milp` 和 HiGHS 后端。

设计空间迭代仍使用快速确定性筛选，只有最终 `LongHorizonPlanningAgent` 运行 MILP，避免每个
候选方案重复执行整数规划。若求解器不可用、超时或模型不可行，系统保留原优先级贪心算法作为
显式回退，并在 `long_horizon.optimization` 中记录原因，不允许静默降级。

## 2. 决策变量

- 每个任务请求在每个合法开始时间建立一个二进制候选变量。
- 每个自动下行窗口最多选择一个开始时间。
- 被选择的下行窗口拥有连续数据下传量变量，上限由窗口时长、链路速率和协议效率决定。
- 同一任务最多选择一个候选；强制任务必须且只能选择一个候选。

为了限制模型规模，单个请求默认最多保留 300 个均匀覆盖的候选开始时间。自动下行窗口使用
窗口起点、中点和最晚开始点三个候选。

## 3. 硬约束

1. 轨道可见窗口、最早开始时间和任务截止期。
2. 同一任务唯一选择和强制任务完成。
3. 活动时间互斥，以及不同姿态目标之间的最小转换时间。
4. 相对默认模式的增量能量预算。
5. 任意事件边界处的存储非负和容量上限。
6. 下传数据量不得超过被选择窗口的链路容量。
7. 默认要求规划边界新增数据积压为 0；任务可显式设置允许积压。
8. 任务显式提供的各模式热运行时长上限。

热运行时长没有全局默认值。系统不能在缺少散热器、节点温限和热时间常数证据时虚构通用热约束；
未配置时 `thermal_constraints_active` 为 `false`，最终方案仍由瞬态热 Agent 和后验资源回放验证。

## 4. 目标函数

优化器优先最大化任务价值，并使用很小的优先级项作为同价值任务的确定性决胜条件。强制任务由
等式约束保证，不再使用巨大惩罚权重，避免求解器相对容差掩盖低价值任务。数据下传量作为次级
目标；未传输数据的空下行窗口带有极小选择成本，因此不会进入最终计划。

## 5. 后验验证

MILP 使用可解释线性约束进行选择，求解后必须把完整分钟级模式序列重新送入确定性资源仿真，检查：

- 强制任务完成率。
- 最低电池 SOC 和未满足负载。
- 存储溢出和规划边界数据积压。
- 实际生成与下传数据。

`long_horizon.optimization.post_solve_status` 只有在全部检查通过时才为 `pass`。最终发布规则
`long_horizon_optimization_post_solve` 会阻止后验回放失败的优化计划发布。

## 6. 可选配置

```yaml
long_horizon:
  optimizer:
    enabled: true
    time_limit_seconds: 20
    max_candidates_per_request: 300
    minimum_transition_min: 1
    maximum_final_backlog_gb: 0
    thermal_mode_limits_min:
      payload_imaging: 120
  robustness:
    enabled: true
    window_start_delay_min: 1
    window_end_advance_min: 1
    eclipse_margin_min: 1
```

所有限制必须来自任务需求、热分析或运行规则。不得为了让求解器通过而任意增加电池、存储、下行
窗口或热运行时长。
