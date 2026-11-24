# 架构师盘点与架构漫游（Design Audit & Architecture Tour）

## 第一步：把仓库切成“设计层”和“杂活层”

拿到仓库先跑：

```bash
codeatlas outline -r <repo>
codeatlas status -r <repo>
```

读 README 和每个核心区域的 `codeatlas context region:<id> -r <repo>`，挑 4–8 个最关键的文件用 `codeatlas show <path> --code -r <repo>` 读真实源码，然后做**二分类**：

### ✅ 什么值得做成「设计决策卡」（全仓挑 4–8 个）

必须至少满足以下一条：
1. **存在非显而易见的 Trade-off**：有更朴素的做法 A，但作者选了做法 B（为了解决性能、显存、扩展性、解耦、安全、一致性或体验瓶颈）。
2. **核心抽象 / 数据变形**：定义了整个系统独有的核心模型、状态机、协议或算法转换（换个设计整个仓库都要重写）。
3. **跨模块关键契约**：两个核心子系统之间如何解耦协作（如事件总线、插件/工具注册机制、离线产物与在线服务的契约、流式状态传递）。

### ❌ 什么属于「工程杂活」（绝不做动画卡）

以下一律归入蓝图卡的 `<ex-plumbing>` 黑盒列表，不拍动画：
- CLI 参数解析、环境变量读取、配置文件合并模板
- 启动脚本、进程分发/重试/锁、日志与指标打点
- 单纯的包装类（wrapper）、工厂/装配 boilerplate、普通 CRUD 透传
- 防御性空值检查、边界 guard、语言语法技巧

> **检验标准**：如果面试官问“说说你这个项目最核心的设计”，你**不会**拿它出来讲——那它就是杂活，不要做卡。

---

## 第二步：建 1 条架构决策漫游（`mode: "architecture"`）

不要再把一个大仓库拆成几十步静态调用链！而是建 **1 条**串联全仓核心设计的架构漫游（必要时最多 2 条）：

- **`mode`: `"architecture"`**：
  - 允许 `at` 直接指向 **`region:<id>`**、核心文件或核心符号。
  - **不强制**相邻步骤在 6 跳调用图内可达，所以可以干净地跳过所有中间杂活函数，直接按**“问题 → 架构阶段 → 核心决策”**串联！
- **步骤数**：**4–8 步**。
  - 第 1 步通常挂 `repo-blueprint`（锚定在入口/核心 region 上），或让每一步对应 1 张核心 `decision` 卡。
- **每步 `text`**（20–90 字）：写**“这一环解决了什么核心矛盾 / 为什么这样设计”**，而不是“调用了某函数”。

### 架构漫游 Changeset 示例

```json
{
  "intent": "architecture-tour",
  "tours": [
    {
      "op": "upsert",
      "id": "architecture-overview",
      "mode": "architecture",
      "title": "核心架构与关键设计取舍",
      "summary": "从外部请求进入，穿过核心调度、工具扩展与状态管理，看清本项目最关键的 5 个架构决策。",
      "steps": [
        {
          "at": "region:core-runtime",
          "text": "系统全局蓝图：把执行循环、工具协议与模型适配解耦，将工程杂活压在边界层。",
          "card": "repo-blueprint"
        },
        {
          "at": "src/runtime/loop.py#Runner.run",
          "text": "为什么采用显式状态机循环而非递归调用：控制步数上限、支持中断恢复与流式观测。",
          "card": "dec-explicit-loop"
        }
      ]
    }
  ]
}
```

### 校验与落库

```bash
codeatlas validate -f tour.json -r <repo>
codeatlas apply -f tour.json -r <repo>
codeatlas tours -r <repo>
```

确认每一步都有对应的卡且 `card_ok: true`、`state` 无 `broken`。
