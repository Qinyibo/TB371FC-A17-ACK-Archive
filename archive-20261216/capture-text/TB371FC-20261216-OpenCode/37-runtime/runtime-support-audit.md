# #37 当前内核、模块和镜像运行时配套 · 离线核对

- 时间：2026-12-16（OpenCode-1216-A，接班号 126）
- 类型：纯离线证据/记录核对；未操作设备、未构建/刷写、未改源码。
- 证据：`D:/capture/TB371FC-20261216-OpenCode/MEDIA32/postflash-verify.md`、`04-qmp/post-boot-20261216-check.txt`、`Night-1216-0237/Recheck/PNO/{gate.log,modules.json,check.tsv,on-device-ids.tsv}`、`Recheck/Runtime/runtime-scan-01.txt`、`Night-1216-0237/Recheck/OVERNIGHT-ADDENDUM-20261216.md` 4d、`D:/TB371FC-Project/DEVICE.json`、`CURRENT.md`、产品源码 `device.mk` 等。

## 1. 已证事实

- 当前设备记录（android_verified，2026-12-16 14:57 +08:00）：A 槽，`boot_a=QMP01`（31,657,984 B，SHA256 `3a376b41…`）、`vendor_a=PNO01`（110,534,656 B，SHA256 `a3e011a7…`）、`system_a=MEDIA32`（1,330,266,112 B，回读 `c1861cbf…`），`ro.zygote=zygote64`，USB+无线双路同启动，泵保持 `enable=0`。
- MEDIA32 刷后验证：
  - `boot_a` 前 31,657,984 B 回读仍为 QMP01 `3a376b41…`，system_a 回读 `c1861cbf…`，未动 vendor B 槽/bootloader/GPT；
  - 重启后 `sys.boot_completed=1`、`init.svc.media=running`，`mediaserver64` 以 `u:r:mediaserver:s0` 运行，旧 `/system/bin/mediaserver` 与 `mediaserver.rc` 已移除，新增文件标签正确；
  - 静默 H.264 解码 35 帧，无新增 tombstone/`gralloc-mapper is missing`/缺库/找不到 rc。
- QMP01 启动后只读检查（04-qmp/post-boot）：`phy_qcom_qmp_combo 114688 4 - Live`、依赖 `aux_bridge/typec` 正常；USB `connected=true`/ufp/sink/device；17EF:6175 Consumer/Keyboard/Touchpad 在线；dmesg 无 Invalid module format/version disagree/deferred probe/QMP 重复关钟告警。
- PNO01 增量门禁记录（PNO/gate.log、modules.json）：
  - vendor 条目由 695→696，仅新增 `overlay/TB371FCWifi.apk`，无未标记项；`COMPATIBLE`/`SWPNO_GATE_OK`；
  - `loaded_names=121`、`matched_live_names=121`、`live_only=0`、`packaged=121`、`board_bad_modules=0`、`board_mismatches=0`、`trial_bad_modules=0`、`trial_mismatches=0`、`imports=6895`、`unversioned_imports=0`；`boot=106` + `vendor=15`，load order boot 106/vendor rc 15；
  - `Android ELF64 196, pinned 4 KiB exceptions 26`（对齐门禁历史记录；例外原始清单未在本次重新核，见 #41）。
- 既有运行态盘点 `runtime-scan-01.txt`：`dumpsys -l` 300 服务；19 个原生 AIDL HAL 进程在线；VAB 元数据 `apexd-snapshotde stopped`、`update_engine running`、`/metadata/ota/snapshots` 存在但空、`media.drm` 未找到；`lshal` 仅路径无完整输出。
- 工作树仍有 3 个他人未提交文件：`device.mk`（含 `charger_res_images_vendor`）、`sepolicy/vendor/file_contexts`、`sepolicy/vendor/hal_tb371fc.te`；这些改动**不在当前 PNO01/已验镜像内**，不能按已实装计入 #37。`power/Android.bp` 已还原，未夹带提交。

## 2. 缺口与不能外推的点

1. **当前同一次启动的完整模块一致性缺快照**：PNO01 的 121/121 模块匹配是 PNO01 门禁时已有记录；MEDIA32 刷后和 QMP01 启动后只重点核了 phy/QMP/USB/键盘与部分 dmesg，尚未有同一 `boot_id` 下 `uname -a`/`/proc/version`、`/proc/modules`/`lsmod`、全部 boot/vendor 模块文件名与 SHA-256/vermagic/导入表、`init` 加载日志的完整对照，不能用不同窗口记录拼接成当前完整通过。
2. **镜像与源码/产物漂移风险**：PNO01=旧 vendor 树增量+WiFi overlay；MEDIA32=systemimg 替换；QMP01=boot 镜像单模块替换；3 个未提交源码文件未实装。需在同一启动分别按 `boot_a/vendor_a/system_a` 哈希与构建产物/回退基线对照，不能只按版本标签。
3. **运行时依赖/旧路径未闭环**：`runtime-scan-01.txt` 的时间/启动上下文与当前最新 MEDIA32+QMP01 启动不同；缺完整 `lshal`、maps/linker namespace、VINTF 注册、延迟探测/热插拔和异常恢复证据（#40）；不能用 300 服务或 19 HAL 进程推断所有依赖健康。
4. **4 KiB/16 KiB 边界**：#41 已审计当前保持 4 KiB；26 个 pinned 4 KiB 例外及所有 ELF/OOT/EROFS 对齐未重新逐项核，不能宣称 16 KiB 兼容。
5. **功能/性能验收不因构建/启动通过自动成立**：#08 主动扫描/PNO 深睡、#47 输入、#36 带坞 DP、#09 关机充电等各自仍有未验边界，不能用当前启动正常代替。

## 3. 离线裁定与下一步只读核对（需设备在线/主控授权，静默）

- 当前可确认“已验镜像记录 + QMP01/MEDIA32/PNO01 主要路径 + PNO01 历史 121/121 模块门禁 + 既有 runtime scan 事实”；**#37 还不能离线宣布完整闭环**，不改源码/不重刷/不动未提交文件。
- 下一次设备在线只读同一启动快照：
  1. 身份/启动：`getprop ro.boot.slot_suffix/ro.boot.verifiedbootstate/ro.boot.veritymode/sys.boot_completed`、`/proc/sys/kernel/random/boot_id`、`uname -a`、`/proc/version`；
  2. 镜像：`boot_a` 前 31,657,984 B、`vendor_a`、`system_a` 已记录范围哈希与回退基线对照；
  3. 模块：`/proc/modules`、`lsmod`、boot/vendor `modules.dep`/`modules.load`、`/vendor/lib/modules/*.ko` 与 boot ramdisk 内 `/lib/modules/*.ko` 的 SHA-256/vermagic/CRC/导入表，核对 106+15 与 121/121；`dmesg | grep -Ei 'Loading module|Loaded kernel module|disagrees|Invalid module format|deferred probe'`；
  4. 服务/属性：`lshal -l`、`getprop | grep init.svc`、`dumpsys -l`、`/vendor/etc/vintf` 与已验产物/源码声明差异；保持默许静默，不读隐私、不触发危险外设。
- 只有上述同启动快照通过后才更新设备记录为 #37 verified；否则按缺口分别挂起。

## 4. 交付

- 本报告归档 `D:/capture/TB371FC-20261216-OpenCode/37-runtime/runtime-support-audit.md`，已同步 hub；未操作设备、未改代码/镜像。
