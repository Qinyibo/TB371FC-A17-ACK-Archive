1. 观察点：StatusBarRoot 用 Final 读取 down/未拦截事件，只有子节点未消费（isConsumed=false）且位移超 touchSlop 才进入拦截。
2. isConsumed：确认子视图是否先消费 MOVE，导致 exceedsTouchSlop 分支永不触发；拦截后改用 Initial 并 consume 后续事件。
3. 门槛：阈值是二维 getDistance()（position 与 downPosition 的欧氏距离）大于 touchSlop，不是只看垂直位移；超阈值后先回调 onDragStarted，再把缓存 DOWN/MOVE 回放到 shade 根视图。
4. 回放链：按 downtime+displayId 对照 StatusBarRoot(cached)→StatusBarRoot→SceneWindowRootView→SceneContainer 是否缺环；可见层次只表示该组内命中的阶段集合（按固定展示顺序），不代表事件时序。
5. 显示器复核：先核对 onShadeExpansionIntent 选中的显示与 shade 窗口/LayerStack 归属，再判断 SceneContainer 的 result。
6. 判据：result=true 只说明事件被接收；缺上游记录只说明日志未出现，不证明该层没有分发，需结合日志覆盖范围判断。链路缺环先修上游；已进入 Shade 但不可见则停止改手势，转查 display、LayerStack 与窗口。
