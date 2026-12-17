# #03 DWC3 ep0out -110 · 离线根因核对与隔离诊断补丁

- 时间：2026-12-16（OpenCode-1216-A，接班号 57）
- 类型：离线日志/源码核对 + 隔离补丁 + overlay Werror 编译；未刷机、未物理拔插、未触发角色切换、未改原始干净树/产品 Git。
- 证据：`D:/capture/TB371FC-20261216-OpenCode/USB-live-1718/README.md`、`dmesg-tail.txt`、`state.txt`；`D:/capture/TB371FC-20261215-P0/USB3/DockWR02/dp-dwc3-ep0.txt`；`D:/capture/TB371FC-20261215-P0/Night-1216-0237/03-dwc3/dwc3.patch` 与 `CHECKS.md`（已有旧补丁，不重复声称新发现）。

## 1. 现场时序复核（已有证据）
USB-live-1718（uptime ~3378，单线插回电脑）：
- 3378.036 s：Type-C `smb5 icl req=500mA → 0mA`；3378.042–3388.058 s：xHCI remove、USB bus deregister（角色切回 device）。
- 3378.220 s：`TB371FC_KDIAG: usb_irq registered irq=252`（UDC bind 的 `dwc3_gadget_start` 已注册 IRQ）。
- 3378.277 s：`dwc3 a600000.usb: failed to enable ep0out`（IRQ 注册后约 57 ms，非 5 s 级超时；期间无 `DWC3 controller soft reset failed`、无 `No resource`/`UNKNOWN cmd status`）。
- 3381.733 s：`wait for SETUP phase timed out`（`dwc3_gadget_soft_disconnect` 等待 `ep0_in_setup` 完成超时；`DWC3_PULL_UP_TIMEOUT` 约 500 ms + 后续流程）；3381.737 s：`failed to set STALL on ep0out`；3381.741 s：`ep0 out start transfer failed: -110`。
- 3385.734 / 3389.806 s：`request ... was not queued to ep0out`，随后 HAL 重新绑定 UDC，重复 `usb_irq registered` → 约 59 ms 后再次 `failed to enable ep0out`。
- `state.txt`：UDC `not attached`、Android `connected=false`，与 gadget 未进入可用状态一致。
DockWR02（989 s）：同样在 989.958 s `failed to enable ep0out`，之后 995.32 s 才出现 QMP `pipe_clk already disabled/unprepared`（#04 QMP01 已单独修复 QMP 所有权/返回值；不能把两者混成一个补丁）。

## 2. 源码路径核对
- `drivers/usb/dwc3/gadget.c:2790` `dwc3_gadget_soft_connect()`：先 `dwc3_core_soft_reset()`（检查返回值），然后 `dwc3_event_buffers_setup()`，再调用 `__dwc3_gadget_start(dwc)`。**原代码忽略 `__dwc3_gadget_start()` 返回值**并继续 `dwc3_gadget_run_stop(dwc, true)`，导致 ep0 未初始化时控制器仍被启动；这是旧 `03-dwc3/dwc3.patch` 已修复的问题（旧 host.log：125 组合中旧实现 20 次失败后继续启动，修复后 0 次）。
- `gadget.c:2932` `__dwc3_gadget_start()`：`dwc3_gadget_start_config(dwc,0)` 失败会打印 `failed to config endpoints`；现场只有 `failed to enable ep0out`，说明 `DEPSTARTCFG` 已成功，失败发生在随后第一个 `eps[0]` 的 `__dwc3_gadget_ep_enable(dep, DEPCFG_ACTION_INIT)`（gadget.c:2995）。
- `__dwc3_gadget_ep_enable()`（gadget.c:918）对 ep0out 的可能失败步骤：
  1. `dwc3_gadget_resize_tx_fifos()`：`do_fifo_resize` 关闭或 control/ep0 早退，正常返回 0；
  2. `dwc3_gadget_set_ep_config()` → `dwc3_send_gadget_ep_cmd(DEPCMD_SETEPCONFIG)`（gadget.c:664）；
  3. `dwc3_gadget_set_xfer_resource()` → `dwc3_send_gadget_ep_cmd(DEPCMD_SETTRANSFRESOURCE)`（gadget.c:534）。
  现场无 `No resource for ep0out` / `UNKNOWN cmd status` 警报，最符合 `dwc3_send_gadget_ep_cmd()` 的 5000 次轮询后 `-ETIMEDOUT`（-110）；但旧日志只打印 `failed to enable ep0out` 未打印 ret 和具体失败子步骤，**无法仅凭现有日志区分 SETEPCONFIG 还是 SETTRANSFRESOURCE 超时，以及根因是角色切换后 DWC3/PHY 时钟/pipe_clk 状态还是其他控制器状态**。
- 后续 `wait for SETUP phase timed out` / `ep0 out start transfer failed -110` / `not queued to ep0out` 可由第一次 start 失败后的状态解释：`__dwc3_gadget_start()` 在设置 `ep0state = EP0_SETUP_PHASE` 和 `dwc3_ep0_out_start()` 之前就返回，旧 soft_connect 却仍 run_stop；随后 HAL 重新配置/停止 gadget 触发 `dwc3_gadget_soft_disconnect()`，因 `ep0state != EP0_SETUP_PHASE` 等待 SETUP 超时，再 reset state/启动 ep0 transfer 时 DWC3 命令仍超时。
- 另核 `core.c:165 __dwc3_set_mode()`：DEVICE 分支的 `dwc3_core_soft_reset()` 返回值未检查，`dwc3_gadget_init()` 失败仅打印日志；`dwc3_core_soft_reset` 定义（core.c:323）超时会打印 `DWC3 controller soft reset failed`，本次现场未出现该日志，故不是本次直接首错。`phy-qcom-qmp-combo.c:3926 qmp_combo_usb_set_mode()` 仅记录 `qmp->phy_mode` 不重新 power cycle，这是后续现场诊断需一并留证的观察点（不改动）。

## 3. 本轮新增隔离补丁（包含旧 soft_connect 修复 + 定位日志/错误传播）
- 补丁：`D:/capture/TB371FC-20261216-OpenCode/03-dwc3/dwc3-ep0-diagnostic.patch`
  - SHA256 `daad6542523063225dab3c9ed0b78aa5e1c18f43af79a411dde926e8928a90a1`
  - 基线：`clean/src/drivers/usb/dwc3/gadget.c` SHA256 `1da25dd7435207d5827a14962eea1724fb19dfaeb24a14107dfc9b51ec5806ff`
  - 改动仅 `gadget.c` 5 个 hunk：
    1. `dwc3_gadget_soft_connect()` 检查 `__dwc3_gadget_start()` 返回值，失败打印 `failed to start gadget: %d` 并返回，不再 `run_stop(true)`（覆盖旧 03 补丁修复）；
    2. `__dwc3_gadget_ep_enable()` 对 `set_ep_config` 与 `set_xfer_resource` 失败分别打印 `%s: set_ep_config failed: %d` / `%s: set_xfer_resource failed: %d`；
    3. `__dwc3_gadget_start()` 的 `start_config` 失败补充 `%d` ret；ep0out/ep0in enable 失败补充 `%d` ret（现场可一眼区分 -110 timeout 与 -EINVAL/-ENOMEM 等）。
- 隔离验证：
  - `dp03_build_iso.sh` 在独立 overlay `dwc3-iso-1216` 内 `patch --forward --fuzz=0` dry-run + apply 通过；
  - clang r596125、`ARCH=arm64 LLVM=1`、`KCFLAGS="-Werror ..."` 编译 `drivers/usb/dwc3/gadget.o` 退出码 0，日志仅 `CC drivers/usb/dwc3/gadget.o`，无 warning/error；
  - 候选对象 `gadget.o.candidate` SHA256 `23f847efad7a50dfc55eae770091547d9192f4a7311af613b493d29c8fe107cf`（599,120 B）；
  - 原始干净树 `gadget.c` / `gadget.o` 哈希未变（`ORIG_SRC_UNCHANGED=yes`、`ORIG_OBJ_UNCHANGED=yes`）。
- 证据：`build-dwc3-iso.log`、`built-dwc3-gadget-obj.sha256`。

## 4. 结论与剩余条件
- 已在既有旧补丁基础上补齐“失败步骤/返回码可观测性”，并确认旧补丁逻辑在隔离构建下通过；**仍不能在离线断言 ep0out 首次 -110 的最终根因**（需下次现场带此诊断补丁采集 `set_ep_config`/`set_xfer_resource` 哪一步超时及控制器/PHY寄存器状态）。
- 未提交、未刷入、未生成 boot 镜像；任何真机复现/刷入需 Gemini 复核、专项授权与安全条件（禁止脚本自动重置、物理拔插或带坞危险场景）。当前设备保持 `boot_a=QMP01（#04 已验）`、`system_a=MEDIA32`，未改动。
