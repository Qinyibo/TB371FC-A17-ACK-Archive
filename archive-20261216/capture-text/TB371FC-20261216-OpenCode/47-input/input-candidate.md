# #47 横屏左右下拉失效 · InputDispatcher 离线补丁候选与测试设计

- 时间：2026-12-16（会话 OpenCode-1216-A，接班号 28）
- 类型：**仅离线分析/候选补丁**；未修改正式 framework/AOSP 源树、未编译 system/inputflinger、未刷写、未操作设备
- 依据与既有现场证据（只读）：
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Shade/after-cursor-move.txt`：`CursorStatesByDisplay` 中同时存在 `DeviceId(8)` 悬停在 `635ca1c StatusBar`（1840,1608.8）与 `DeviceId(10)` 悬停在 Launcher；`DeviceId(8)` 对应旧 touchpad/键盘设备。
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Shade/diag-statusbar-dup.txt`：`TouchStatesByDisplay` 中存在 `635ca1c StatusBar` FOREGROUND。
  - `D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Shade/diag-touchstate.txt`、`diag-cursorstate.txt`、`diag-cause-no-touchpad.txt`、`real-filtered.log`、`after-reboot-clean.txt`。
  - 源码：`/mnt/aosp17/aosp17-qpr2-work/frameworks/native/services/inputflinger/dispatcher/InputDispatcher.cpp`（基线未改）：
    - `InputDispatcher::findTouchedForegroundWindow()` 约 6520–6542 行；
    - `InputDispatcher::notifyInputDevicesChanged()` 约 4873–4878 行；
    - `InputDispatcher::DispatcherTouchState::removeAllPointersForDevice()` 约 8168–8173 行（调用 `TouchState::removeAllPointersForDevice()` 会清空触控/hover 指针并 `clearWindowsWithoutPointers()`）。
- 候选补丁：`D:/capture/TB371FC-20261216-OpenCode/47-input/47-inputdispatcher-stale-device-dedupe.patch`
  - SHA256：`70a717cf97ae1e25bb5635a9fc41d1cc345733ec880a57c533b9befddd287926`
  - 候选完整源：`D:/capture/TB371FC-20261216-OpenCode/47-input/candidate/InputDispatcher.cpp`
  - 应用校验：在副本上 `patch --batch --forward --fuzz=0 --dry-run -p1` 与实际打补丁均通过，与候选源逐字节一致（`APPLY_TEST_OK`）；测试副本已删除。
  - **尚未编译、未运行 InputDispatcher 单测、未上机，不构成已修复声明。**

## 1. 两个独立缺陷与最小改动

### A. `findTouchedForegroundWindow` 把同一窗口在两个状态表中的记录重复计数

原逻辑遍历 `forTouchAndCursorStatesOnDisplay`（先 `mTouchStatesByDisplay`，再 `mCursorStateByDisplay`），任何带 `FOREGROUND` 的 `TouchedWindow` 都会设置/覆盖 `touchedForegroundWindow`；第二次遇到同一个 `StatusBar`（touch 状态与 cursor hover 状态各一次）时打印
`Two or more foreground windows: 635ca1c StatusBar and 635ca1c StatusBar` 并把结果置空。

候选改为按窗口 token 去重：
- 第一次遇到 `FOREGROUND` 窗口，记录 `window.windowHandle`；
- 再次遇到同一 `getToken()` 的前台窗口，视为同窗口，不算冲突；
- 遇到不同 token 的前台窗口才打印原告警并返回 `nullptr`（保持“两个不同前台窗口时不擅自选择”的隔离原则）。

这与 `diag-cause-no-touchpad`/`after-cursor-move` 中旧设备 cursor 残留是并列的两层原因；即使清掉旧 cursor，同一 StatusBar 同时在 touch 与 cursor 前台状态也可触发相同 “Two or more foreground windows” 阻断。

### B. `notifyInputDevicesChanged` 未清理已移除输入设备的指针状态

原逻辑只有 `resetKeyRepeatLocked(); mInputDevices = args.inputDeviceInfos;`，没有处理消失设备留下的 TouchState/CursorState 指针。触摸板/键盘 detach 后不再有 `UP/HOVER_EXIT`，旧 `DeviceId(8)` 的 hover 留在 `CursorStatesByDisplay`，长期把 `StatusBar` 标成 `FOREGROUND`。

候选在更新 `mInputDevices` 前比较旧设备列表与新列表；对不再存在的旧设备 ID 调用已有的 `mTouchStates.removeAllPointersForDevice(oldDevice.getId())`（该接口同时遍历 touch 与 cursor 状态，移除该设备的 touching/hovering 指针并清理空窗口）。这复用现有 dispatcher 所有权实现，不新增全局守护/粘合层，不触碰其他设备的指针。
- 注意：`removeAllPointersForDevice` 只移除该 deviceId 的指针；手指触控（如 `DeviceId(-1)`）不会因为键盘/触控板设备移除而被清掉。
- 候选未改 `TouchState` 或 `WindowInfo` 数据结构；未改任何 SystemUI/弹窗层。

## 2. 离线测试设计（需授权后在一致 AOSP 树运行）

运行 `InputDispatcher_test` 相关用例，新增/复用以下负例与正例：

1. **同窗口重复前台（去重）**：设置 `TouchState` 窗口 W(touch, FOREGROUND, DeviceId(-1)) 与 `CursorState` 窗口 W(hover, FOREGROUND, DeviceId(8)) 指向同一 WindowInfoHandle/token；调用 `transferTouchOnDisplay`/`findTouchedForegroundWindow` 应返回 W、不记录 “Two or more foreground windows”。
2. **两个不同前台窗口（保持隔离）**：W1、W2 均 FOREGROUND；应返回 `nullptr` 并打印告警，不选第一个。
3. **旧设备移除清 hover**：cursor state 同时含 DeviceId(8) hover 在 W1、DeviceId(10) hover 在 W2；发送 `notifyInputDevicesChanged` 新设备列表仅含 10；处理后 dump 不再出现 DeviceId(8)，`findTouchedForegroundWindow` 返回 W2；随后 transferTouch 成功。
4. **键盘 detach/re-add**：`DeviceId(8)` 的 touchpad hover + `DeviceId(-1)` 手指 touch 并存，移除 8 后手指 touch 仍在、可继续 UP/手势；重新添加新 ID 不产生幽灵指针。
5. **不同 display / 拓扑**：display 0 与 display 1 各自前台窗口不互相干扰；cursor state 仍按 primary display id 归类。
6. **弹窗外接屏场景**：`ExternalDisplayConnectionDialog` 存在时仅验证输入策略仍受弹窗约束（不自动按键选择取消/镜像/不再询问）。
7. **真机验收（授权后）**：无坞横竖屏左右下拉正常；接坞+HDMI 外接屏确认框可正常取消；触控板悬停顶栏后移开/断连重连后三组真实手指下拉均正常；不复用“重启后恢复”作为通过依据。

## 3. 授权边界与下一步

- 涉及 `frameworks/native/services/inputflinger` 系统库/系统镜像修改；按 V3.8 与项目约束，**需主控/机主专项授权**后才可应用到正式树、编译 system 镜像或上机更新。
- 当前只交付独立补丁与测试设计，不修改产品工作树未提交文件，不重刷 system_a，不重启清现场，不自动操作对话框。
- 若获得授权：先在隔离 AOSP 工作树应用候选、编译 `libinputflinger.so`/相关测试并跑上述单测；通过后再评估 system 镜像构建、回退点（system_a 更新前哈希与旧镜像）与真机单变量验证；禁止与 #04 QMP 补丁同轮改动。
