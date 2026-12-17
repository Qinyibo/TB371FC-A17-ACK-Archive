# #10 SMB1396 禁用跳过写入 · 按 Gemini 复核意见修正的 v2 隔离候选

- 时间：2026-12-16（OpenCode-1216-A，接班号 99）
- 类型：离线修改 + 隔离 overlay `-Werror` 编译 + 主机夹具负例测试；**未刷入、未加载到设备、未启泵/提压；设备继续 enable=0**。
- 触发：Gemini 20261216 response 对 v1 `pps-skip-hw-when-disabled.patch` 判“需修改”：半初始化失败后 `hw_initialized=false` 使 teardown 跳过停泵确认；enable 动态切换与 poll/remove/shutdown 并发竞态。v1 原文件与原件哈希保持不变。

## 1. v2 修改（基线仍为 `PPS-Feedback01/new.c`）

- 新补丁：`D:/capture/TB371FC-20261216-OpenCode/10-charge/pps-skip-hw-when-disabled-v2.patch`
  - SHA256 `d80d4b0478ccdaff27c1769047863d2deb9eb5a9999b78fd03dbcd13826a70c9`
- 新候选源：`tb371fc_smb1396_pps.c.v2` / `tb371fc_smb1396_pps.c.v2.candidate`
  - SHA256 `85f54f97d77c403d7a36cdca36e066d815a7b98b6e89417968203b5257ca131b`
- 改动：
  1. `bool hw_initialized` 改为三态 `enum smb_hw_state { SMB_HW_UNINIT, SMB_HW_INIT_FAILED, SMB_HW_READY }`，结构体字段 `hw_state`。
  2. `smb_hw_init_locked()` 保留原初始化序列；外层 `smb_hw_init()` 成功置 `SMB_HW_READY`，任何失败先置 `SMB_HW_INIT_FAILED` 并立即调用 `smb_hw_rollback()`（经 `smb_confirm_switcher_off()` 关闭并读回确认 switcher/DC-DC 状态）；回滚失败记录限速错误日志。
  3. `probe()` 初始化 `hw_state=SMB_HW_UNINIT`；只有 `enable=true` 才初始化，且由 `enable_lock` 与模块参数写入互斥；失败返回错误。
  4. `smb_poll_work()` 在 `enable_lock + chip->lock` 下运行；`hw_state == SMB_HW_UNINIT` 时惰性初始化，失败保持 `SMB_HW_INIT_FAILED` 并**锁存**（enable 保持 true 时后续轮询不重复重试/写寄存器，避免 I2C 故障无限刷屏）；只有一轮 `enable=false` 轮询置 `was_disabled=true` 后，下一次 enable=true 才重新武装并重试初始化；`state` 保持不进入 CP。 
  5. `enable` 由普通 `module_param()` 改为 `module_param_cb()` + `enable_lock` 保护 set/get；runtime sysfs 切换与 poll/probe 初始化不会交错。
  6. `remove()/shutdown` 保持先 `cancel_delayed_work_sync()` 再加 `chip->lock`；只要 `hw_state != SMB_HW_UNINIT`（含 `SMB_HW_INIT_FAILED`）就执行最多 3 次停泵确认；只有从未触碰硬件的 `SMB_HW_UNINIT` 才跳过。
- **未包含**：不改电芯/温控/限流阈值，不启用 PPS；`smb_hw_rollback()` 仅调用现有 switcher-off 确认，不新增寄存器写点。

## 2. 隔离编译与主机夹具测试

- 隔离 overlay：`/mnt/aosp17/tb371fc-p0-clock-1215/pps-skip-v2-iso-1216`；`patch --forward --fuzz=0` dry-run+apply 通过，补丁后源与 `tb371fc_smb1396_pps.c.v2` 字节一致。
- 构建：`pps_skip_v2_build_iso.sh`，clang r596125、`ARCH=arm64 LLVM=1`、`KCFLAGS=-Werror` 编译模块成功（日志 `build-pps-skip-v2-iso.log`）；原 clean 树 `oot/pps/tb371fc_smb1396_pps.c/.ko` 哈希未变（`ORIG_OOT_SRC_UNCHANGED=yes`、`ORIG_OOT_KO_UNCHANGED=yes`）。
- 候选模块：`tb371fc_smb1396_pps.ko.v2.candidate`（423,904 B）
  - SHA256 `ce97c5e958e449b502ccc3a3c8af581ad2d58afb8dc1734924255e7bd573a90c`
- 主机夹具：`test_work_v2/gen_pps_test_v2.py` + `tests_v2_template.c`（`-Wall -Werror -fsanitize=undefined`）结果：
  - `original=0 high current feedback=6500 command_delta=-40`
  - `PASS 25 cases (incl v2 tri-state rollback/teardown/disabled); offline only`
  - 新增覆盖：禁用空闲零寄存器访问；禁用活动路径停泵确认；惰性初始化成功；`smb_hw_init` 末步 DAC 失败触发 `INIT_FAILED` + 立即回滚；`INIT_FAILED` 在 enable=true 连续轮询中锁存不重试；enable=false 一轮后重新 enable 可重试；`INIT_FAILED` 后 remove 仍执行停泵确认且先 cancel 后加锁；`UNINIT` remove 零硬件访问；回滚读失败仍保持 `INIT_FAILED` 且 teardown 重试 3 次（2 次 msleep）。
- 原始 v1 候选与 PPS-Feedback01.patch 哈希保持不变；未改产品树、未提交、未上机。

## 3. 边界与下一步

- v2 仍为隔离候选，不是已验修复；按 Gemini 意见还需复核（含新的 `enable_lock`/`module_param_cb` 锁序、rollback 路径与内核版本 API 兼容性）。当前设备板级 init 仍 `enable=0`，泵保持禁用。
- 任何上机/合入前仍需专项授权、电芯/热规格与硬件保护依据、刷前重新核对与 Gemini 刷前复核；禁止把该模块直接用于升压或启泵。
