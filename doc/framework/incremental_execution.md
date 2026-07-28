# 增量执行与内容哈希缓存

## 1. 使用方式

普通工作流默认执行全部 Agent：

```python
WorkflowRunner(profile).run()
```

只有调用方明确要求时才启用增量模式：

```python
WorkflowRunner(profile).run(incremental=True)
```

自然语言入口 `compile_and_run_mission(requirement_text, incremental=True)` 使用同一机制。需要刷新
知识检索、外部 API 结果或全部仿真时，应运行默认全量模式，不应强制复用缓存。

## 2. 缓存内容

每次完整或增量运行都会写入：

```text
tasks/<scenario>/outputs/state/execution_cache.json
```

缓存清单保存工作流版本、核心源码/配置运行时指纹、外部求解器指纹、输入任务配置快照，以及每个
步骤输出的 SHA-256 内容哈希。完整 Agent 输出仍以 `design_state.json` 为唯一状态来源，缓存清单
不复制第二份设计状态。

## 3. 安全失效规则

`configs/incremental_execution.yaml` 把任务配置路径映射到直接受影响的工作流步骤。例如：

- `long_horizon` 只直接失效长期规划。
- `simulation_overrides` 直接失效工程仿真。
- `operations.environment` 失效轨道工程仿真、运行时序和长期规划。
- `budgets` 从设计循环开始失效，随后根据真实输出变化传播。

无法映射的配置路径会触发全量重算。工作流版本变化，或根目录 Python、`rag/*.py`、
`configs/*.yaml` 的运行时指纹变化，也会触发全量重算。

GMAT、Gmsh 和 CalculiX 等当前启用且参与结果的可执行文件使用完整 SHA-256 指纹。活动求解器
变化只直接失效 `engineering_simulation`，再根据仿真输出是否变化决定是否向下游传播。当前未启用
的 ANSYS 和仅用于交互查看的 PrePoMax 仍记录库存指纹，但不会使日常仿真缓存失效。

## 4. 动态依赖传播

直接失效的步骤重新执行后，新输出哈希与旧输出比较：

- 输出发生变化时，依赖该状态的下游步骤重新执行。
- 输出未变化时，失效传播在该步骤停止，下游可继续使用缓存。
- 文档步骤使用 `all_previous` 缓存依赖，任何前序状态改变都会重新生成报告。

这比静态地“从修改点一直重跑到末尾”更高效，同时避免验证状态相同但报告内容已经变化的错误复用。

## 5. 外部产物检查

缓存命中前会检查 STEP、Gmsh 网格、CalculiX 输入和结果等关键文件是否仍存在。内容哈希匹配但
外部产物缺失时，对应 Agent 必须重新执行。缓存不能用于绕过 CAD、网格或求解结果缺失。

## 6. 审计状态

每次运行在 `design_state.json` 中写入 `incremental_execution`：

- 配置变化路径。
- 直接失效步骤。
- 缓存命中和实际执行步骤。
- 每一步复用或重算原因。
- 是否因为缓存缺失、版本变化、运行时指纹变化或未知配置而全量重算。

工作流 trace 中的缓存复用步骤包含 `cache_hit: true`。因此任何输出都可以追溯到本次计算或已验证缓存。

## 7. 当前边界

- 当前缓存以任务输出目录为作用域，不跨任务共享完整 Agent 输出。
- `.env` 中密钥和联网服务端内容不进入缓存指纹；需要刷新联网证据时必须使用全量模式。
- 内容哈希和可执行文件哈希能够识别本地二进制替换，但不能证明操作系统、驱动、许可证服务或
  外部运行库完全一致。
