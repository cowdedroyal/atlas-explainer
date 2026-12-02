# 质量门禁（去黑话 + 活体动画 + 最小单位 IO 核查）

## §1 主代理派发 Builder 前的 2 项速查

1. **`glossary.yaml` 真去黑话了吗？**
   - 每个词条是否都写清了 **内存真身（`shape`） + 大白话实质（`what`） + 真实例子（`example`）**？严禁“把 `input_guardrails` 翻译成输入护栏”式的字面复读。
2. **全片唯一贯穿例子定死了吗 & 探矿子代理关闭了吗？**
   - 确保所有 Builder 共用同一个具体输入例子（这样从主骨架到亮点卡的 `in` / `out` 真值能前后呼应），且探矿子代理已全部释放槽位。

---

## §2 `codeatlas card compile --apply --tour` 后的收口检查

编译器已自动拦截：空壳静态图（强制 `patch`/`append`/`badge` 动态演进）、误塞整份大文件（强制绑定 `path#Symbol` 最小单位）、`in`/`out` 写成句子或值里夹中文、**`call`/`fields`/`more`/`sub` 中偷懒写 `...` / `…` 省略号**、`steps` 的 `match` 找不到或 `reads`/`writes` 对不上字段、未闭合 `<a>` 标签与 Chrome 几何碰撞。主代理落库后快速扫一眼两件事即可 `codeatlas build -r <repo>`：

1. **左栏口播语感**：抽查两张卡的 `detail`，确认没有机械复读“你看左上角 / 接着看右边 / 这里你可能会问”，也没有在左栏硬扯“请看右边那三行”；
2. **全套闭环就绪**：`.codemap/glossary.yaml`、`.codemap/explainers/` 各卡（均含 `brief`）与 `.codemap/tours/` 漫游全部 `ok: true`。
3. **右栏流向图**：抽查两帧 `units`，确认 `in`/`out` 默认 `fields` 只列本函数直接读写的字段、复杂嵌套对象配了 `{v, sub}` 可展开（无 `...` 省略号）、可选 `more` 或 `type` 类名完整、`call` 写出真实变量名而非 `(...)`，相邻单位串联时变量名一致。
