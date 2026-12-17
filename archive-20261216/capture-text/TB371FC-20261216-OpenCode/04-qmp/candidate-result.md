# #04 QMP combo mux/switch 返回值与 pipe_clk/common 资源守恒候选 · 修订、Gemini 复核与 boot_a 单变量刷入结果

- 时间：2026-12-16（会话 OpenCode-1216-A）
- 授权：机主明确给予一切权限并同意持续执行；刷入前经 Gemini 桌面 APP 两轮复核并最终明确回复“可刷 / 允许现在执行 fastboot flash boot_a boot-qmp01.img”。
- 范围：仅 A 槽 `boot_a` 常规 Fastboot 单变量更新；未改 `vendor_a`/`system_a`/`dtb`/内核/`B` 槽/`bootloader`/其他分区；未推送远端；未动工作树中 3 个他人未提交改动。

## 1. 修订后补丁（采纳 Gemini 第一轮意见）

- 基线：`/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src/drivers/phy/qualcomm/phy-qcom-qmp-combo.c`
  - SHA256 `f79fc14a1e20a2923ef451a1456563cfc45bb16d7fb8cd320953e09216ce38ff`（构建前后不变）
- 补丁：`D:/capture/TB371FC-20261216-OpenCode/04-qmp/qmp-return-count.patch`
  - SHA256 `a96b2bed6178fd6f3729da9646b5923804be6f4bde1ee962cb7bd14830daa8c2`
- 修订要点：
  1. **完全撤回 runtime_suspend/runtime_resume 改动**，PM 回调恢复基线原样；驱动 probe 本身 `pm_runtime_forbid(dev)`，避免 Gemini 指出的 PM 标志语义/锁风险。
  2. `com_resources_on`：`com_init` 成功置 true；`com_init(force=true)` 错误路径不再递减未持有的 `init_count`；`com_exit` 仅在 `com_resources_on=true` 时关闭 common reset/clks/regulators 并置 false，修复 Gemini 指出的 force-init 失败后 common 资源二次关闭风险。
  3. `usb_pipe_clk_on`：`usb_power_on` 仅在未开时 prepare pipe_clk，成功置 true、超时清理清 false；`usb_power_off` 仅在 true 时 unprepare 并清 false，仍执行 PHY reset/stop 寄存器写入；避免重复 `already disabled/unprepared`。
  4. `typec_switch_set` / `typec_mux_set`：检查 `power_off`/`com_init(true)`/`usb_power_on` 返回值；失败恢复 old orientation/qmpphy mode、跳过 dp_aux_init、返回错误；失败不破坏 USB owner 计数，DP_ONLY 成功才递减，USB 模式 power_on 成功才按原规则递增。
  5. `usb_exit`：仅非零时递减 `usb_init_count`，防 DP_ONLY 后下溢。
- Gemini 指出的非阻断理论边界：若 `com_init(true)` 失败后又有 DP 新消费者调用 `com_init(false)`，入口 `init_count++` 会早返回；当前现场真实故障是 com_init(true) 成功后 usb_power_on 超时（com_resources_on=true），本轮未返工，记录为后续合入前可补强点。

## 2. 离线验证

- 故障注入模型：`qmp-fault-test.c`（gcc `-std=c11 -Wall -Wextra -Werror -O2`，含 common 资源双关钟检测）
  - 基线未打补丁：`SUMMARY: checks=56 failures=28` → `qmp-fault-orig.log` SHA256 `4feef7ea22b662fca30d37427ef8c68bfd617e4ca3fa809213ea1cc22ca4560d`
  - 修订候选：`SUMMARY: checks=56 failures=0` → `qmp-fault-patched.log` SHA256 `1b50398510e36c52781f1eec9dc2084cefc30d8ba4abfaa06c2f5131f2d1fb15`
- overlay 隔离树编译（clang r596125 / 22.0.2，`ARCH=arm64 LLVM=1 -j12 KCFLAGS="-Werror ..."`）成功：
  - unstripped `phy-qcom-qmp-combo.ko` SHA256 `6c5cd5b8ce90100a7062a6ce736d8b3e3f90663f8ccbd013cb55e89b91632116`
  - 仅 `llvm-strip --strip-debug` 后用于 boot 的模块 SHA256 `80e8a2179ade1181ed024223e8f769fe5dfc4c264d515bd066b8cbdeac22a2f5`（174064 B）
  - 原 `align01/clean/out` 模块 SHA256 保持 `432140597b14f9a39090788702d81c00d7f9a3054dcb2c78da0aaa7db4954f3a`
  - 构建日志 `build-iso.log` SHA256 `c8cc84aa125fd7f531a405fa9250c5a18e76e0307bf2c97b169640de060ee6b5`

## 3. ABI/模块一致性核对（相对 boot-kb01 原模块）

从 `boot-kb01.img` ramdisk 解出原模块（`lib/modules/phy-qcom-qmp-combo.ko`, 174688 B, SHA256 `dcc72e6e1dc5bbbac6d64b0b6636dabb4d60d6df0b8d5ab22c35f40b555e662f`）对比候选 stripped 模块：
- `vermagic` 逐字一致：`6.18.65-tb371fc-android16-firststage SMP preempt mod_unload modversions aarch64`
- `depends=aux-bridge,typec` 一致；`.modinfo` 字节内容哈希一致（`1809cb9ba24be1fab27facf192984323bcd79c2878064fa3ac4c7a2f38782228`）
- `CONFIG_MODVERSIONS=y`（`BASIC_MODVERSIONS`）
- 未定义符号集合 60/60 一致（diff 为空）
- `__versions` 中 60 个符号 CRC 映射逐项一致（`VERSIONS_MATCH_OK`；仅链接顺序不同）

## 4. Gemini 桌面 APP 复核（完整回复已按复制按钮全文读取）

- 第一轮：`gemini-review-1.txt` → 结论“需修改后刷”，指出 2 个高风险点（runtime PM flag 竞态/语义 + com_init 失败后 common 资源二次关闭）和 vermagic/CRC 核查要求。
- 第二轮（修订后）：`gemini-review-2.txt` → 结论“可刷（已满足构建 boot-qmp 并单变量刷入 boot_a 验证的标准）”，确认 runtime PM 撤销、com_resources_on 修复、锁路径与 ABI/CRC 均通过；保留一个非阻断理论边界。
- 最终产物复核：`gemini-review-final.txt` → 结论“可刷。允许现在执行 fastboot -s TB371FC-UNIT-A flash boot_a boot-qmp01.img。”详细核对哈希、差异范围、ABI、刷入命令与回退条件均通过。

## 5. 最终镜像与 boot_a 刷入验证

- 镜像：`D:/capture/TB371FC-20261216-OpenCode/04-qmp/boot-qmp01/boot-qmp01.img`
  - size 31657984，SHA256 `3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`
  - 基线：`boot-kb01.img` SHA256 `12738a6650a52f4bfed2372624ce18945de3102bd649a99b3de47a13682147bd`（保留作回退）
  - `empty repack identical=True`；kernel/dtb 哈希与基线一致；cpio 196 entries；仅 `lib/modules/phy-qcom-qmp-combo.ko` payload 变化，metadata_same=True；重新解包验证 `args_same=True kernel_same=True dtb_same=True ramdisk_only_qmp_changed=True`。
- 刷入过程：
  1. `adb -s TB371FC-UNIT-A reboot bootloader` → bootloader 在线；
  2. `fastboot getvar`: current-slot `a`、unlocked `yes`、partition-size:boot_a `0x6000000`；
  3. `fastboot -s TB371FC-UNIT-A flash boot_a boot-qmp01.img`：Sending OKAY、Writing OKAY，rc=0；`fastboot reboot` OKAY；
  4. 等待 18 秒后 USB 设备 `TB371FC-UNIT-A device` 上线。
- 启动后只读验证（`boot-qmp01/verify-after-flash.txt`）：
  - `sys.boot_completed=1`，slot `_a`，uptime 约 49.65 s；
  - `phy_qcom_qmp_combo 114688 4 - Live` 模块已加载；`init: Loaded kernel module /lib/modules/phy-qcom-qmp-combo.ko`；无 `Invalid module format`/`disagrees about version of symbol`/`deferred probe`/`already disabled`/`already unprepared`/`hung task`；
  - UDC `configured`；`dumpsys usb connected=true`、`current_mode=ufp`、`power_role=sink`、`data_role=device`；
  - 输入设备包含 `hid-over-i2c 17EF:6175 Consumer Control`、`Keyboard`、`Touchpad` 与触屏/电源键；无线 ADB 也已恢复（wadb `WIRELESS_OK`，uptime 同步）；
  - **boot_a 回读校验**：`su 0 dd if=/dev/block/by-name/boot_a bs=4096 count=7729 | sha256sum` = `3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`，与刷入镜像逐字节一致。

## 6. 未完成/下一步

- 尚未做带坞/DP 现场验证（本轮按计划不带坞）；下一步可在安全条件允许且不自动做带坞合盖/息屏/自动重训的前提下验证首次 `phy initialization timed-out` 重现时不再出现重复关钟告警（需机主配合接入扩展坞/HDMI，或等待已有现场条件）。
- 单独接线 USB 的 DWC3 ep0out 问题：本次重启后已恢复枚举，但根因未修；仍保留 `#03/#04` 现场证据，后续按适用条件单变量推进。
- 回退方式：如有异常，`fastboot -s TB371FC-UNIT-A flash boot_a boot-kb01.img`（基线哈希 `12738a...`）。
