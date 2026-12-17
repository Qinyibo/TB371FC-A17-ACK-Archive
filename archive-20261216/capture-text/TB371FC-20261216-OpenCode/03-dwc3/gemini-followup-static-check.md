# #03 按 Gemini 复核意见的静态补充核对

- 时间：2026-12-16（OpenCode-1216-A，接班号 96）
- 类型：纯离线源码核对；未操作设备、未改源码/候选、未编译、未刷写。
- 触发：`Gemini-Crosscheck-1216/gemini-response-20261216.md` 对 #03 的要求：确认旧 `soft_connect` 失败路径是否造成 IRQ 泄漏/重复注册，以及 ep0in 失败清理是否完整。

## 核对结果

1. **IRQ 生命周期（无泄漏）**：
   - `drivers/usb/dwc3/gadget.c` `dwc3_gadget_start()`：`request_threaded_irq(dwc->irq_gadget, dwc3_interrupt, dwc3_thread_interrupt, IRQF_SHARED, "dwc3", dwc->ev_buf)` 成功后登记 KDIAG 并设置 `gadget_driver`，然后返回 0；对应释放点 `dwc3_gadget_stop()` 中 `free_irq(dwc->irq_gadget, dwc->ev_buf)`。
   - `drivers/usb/gadget/udc/core.c` `gadget_bind_driver()`：`udc_start`（即上面的 IRQ 注册）之后调用 `usb_udc_connect_control_locked()`；若其内部的 `pullup -> dwc3_gadget_soft_connect()` 返回失败，跳到 `err_connect_control`，执行 `synchronize_irq()` 和 `usb_gadget_udc_stop_locked()`，后者调用 `dwc3_gadget_stop()` -> `free_irq()`。因此旧补丁让 `soft_connect` 失败时直接返回，不会留下未释放的 gadget IRQ，也不会在 UDC 重绑时重复注册同一 IRQ（失败的绑定路径由 UDC core 逆序 stop）。
   - `dwc3_gadget_pullup()` 在调用 soft_connect 前有 `synchronize_irq(dwc->irq_gadget)`；`pullup` 失败路径不自行 free，但归属的 `udc_start/udc_stop` 仍配对处理。
2. **ep0in 失败清理（未破坏原清理标签）**：
   - `__dwc3_gadget_start()`：先 `dwc3_gadget_start_config(dwc, 0)`，失败直接返回；随后启用 `eps[0]`（ep0out），失败 `goto err0` 直接返回；再启用 `eps[1]`（ep0in），失败 `goto err1` -> `__dwc3_gadget_ep_disable(dwc->eps[0])` -> `err0: return ret`。原逆序清理标签保留，本轮诊断补丁未改动该清理流程，只增加错误码/子步骤日志和旧软连接返回值检查。
3. **结论**：Gemini 指出的 IRQ 清理静态核对通过；无需修改 `dwc3-ep0-diagnostic.patch`。另外，现场无 `DWC3 controller soft reset failed` 日志，`core.c __dwc3_set_mode` 的 soft_reset 返回值检查仍应单列候选，不混入本诊断补丁。
- 归档材料：`gadget_start_region.txt`、`udc-stop-region.txt`、`start_region.txt`、`soft_connect_region.txt`。本项仍为离线；真机诊断需安全现场/专项授权，禁止脚本重置或物理拔插复现。
