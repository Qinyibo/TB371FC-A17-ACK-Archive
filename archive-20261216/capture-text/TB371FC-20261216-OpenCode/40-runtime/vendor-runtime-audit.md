# #40 Vendor 原生服务与旧路径残留 · 离线核对

- 时间：2026-12-16（OpenCode-1216-A，接班号 120）
- 类型：纯离线镜像/产品源码/既有运行态采样核对；未操作设备、未改产品树/镜像/rc/sepolicy。
- 证据：`D:/capture/TB371FC-20261215-P0/Night-1216-0237/Recheck/Runtime/runtime-scan-01.txt`；PNO01 镜像只读列出 `40-runtime/pno01-init-list.txt`、`40-runtime/pno01-bin-hw-list.txt`；产品源码 `aosp17/device/lenovo/tb371fc/device.mk`、`rootdir/init.tb371fc.rc`、`health/`、`camera/`、`fingerprint/`、`gatekeeper/`、`bootctrl/`、`lights/`、`power/`、`thermal/`、`usb/`、`venus/`、`vintf/manifest.xml`；仓库 `wifi/README.md`；V3.8 #40 条目。

## 1. 已有事实

- **产品源码形态**：`device.mk` 以 Soong 模块名选择原生 HAL：`boot/lights/power/thermal/usb/usb.gadget/health/camera.provider/fingerprint/gatekeeper/keymint/bluetooth/sensors.multihal/wifi-service/wpa_supplicant/allocator.minigbm/composer.hwc3.drm/videocodec` 等，且注释明确“Use each service's Soong-owned init and VINTF fragments”；`init.tb371fc.rc` 只负责早期挂载、模块加载、cpuset/sysfs 权限等板级动作，不复制旧 `/vendor/etc/init` 脚本或启动旧守护。Source tree 中 `health/` 的 `device.mk` 还带未提交的 `charger_res_images_vendor`（当前 PNO01 镜像尚未包含，不计为实装）。
- **PNO01 镜像静态目录**：
  - `/vendor/bin/hw` 18 个条目：fingerprint、bluetooth、boot、camera.provider、composer.hwc3、gatekeeper、allocator.minigbm、health、lights、media.c2-default、power、keymint、sensors.multihal、thermal、usb、usb.gadget、wifi-service、wpa_supplicant；与 Soong 原生服务/代码块对应，未见旧厂商复制的额外 `.rc` 或脚本入口。
  - `/vendor/etc/init` 条目为对应 Soong/板级 rc（allocator、fingerprint、camera、gatekeeper、health、keymint、sensors、wifi-service、wifi.supplicant、bluetooth、bootctrl、hexagonrpcd、hwc3-drm、audio、gadget、memory、lights、power、venus codec2、thermal、usb-gadget、usb），未见旧 `/data/misc` 服务或 `tb371fc-hall-lid` 入口。
- **既有运行态采样（runtime-scan-01.txt）**：
  - `dumpsys -l` 300 个服务；HAL 进程列表列出 19 个原生 AIDL 名称（keymint、boot、composer、allocator、health、sensors、wifi、bluetooth、lights、power、media.c2、thermal、usb.gadget、usb、audio、audio.effect、fingerprint、camera.provider、gatekeeper）；`lshal` 可执行存在（路径 `/system/bin/lshal`）。
  - VAB 元数据：`apexd-snapshotde` stopped，`update_engine` running，`/metadata/ota` 存在、`/metadata/ota/snapshots` 存在但无内容证据，状态文件空；`media.drm` 服务未找到；具体 OTA/DRM 能力另属 #24/#45，不由本项覆盖。
- **保留的厂商/私有依赖（不能盲删）**：
  - `libvendor.goodix.hardware.biometrics.fingerprint@2.1`、`qseecomd`、`libQSEEComAPI/libdrmfs/libgf_ca/libgf_hal/libgoodixhwfingerprint` 仍用于现有指纹 AIDL 服务内部依赖；`sensors.qti/sensors.ssc/tb371fc.sensors.low_lat.skel/hexagonrpcd` 为闭源 SSC/multihal 私有子层；`tb371fc_*` 板级 OOT 模块与旧厂商固件/数据仍在；这些不是“旧同职责服务”，删除会破坏已验功能。
  - 仓库 `wifi/README.md` 记录上游/旧名 `vendor.wifi_hal_legacy` 指代 AIDL executable 的历史命名；当前 PNO01 init 列表只看到 `android.hardware.wifi-service.rc` 等，仍需在设备侧核实际 `init.svc.*` 与服务注册，不只按文件名判定无残留。

## 2. 证据缺口（为什么不能离线宣布 #40 完成）

1. `runtime-scan-01.txt` 的 `lshal` 只记录路径，没有完整 `lshal -l` / binderized/passthrough 列表；不能据 19 个 HAL 进程名断言所有 HIDL 旧路径/旧动态依赖消失。
2. 缺少每个 HAL 的 `/proc/<pid>/maps`、linker namespace、实际 VINTF 注册、延迟探测/热插拔/异常恢复证据；PNO01 是由旧 vendor 提取增量而来，vendor VINTF/旧库/固件资源可能仍保留历史 HIDL 声明或旧链接路径（只读核对前不可删除/改名）。
3. 无法离线确认已移除设备/旧路径（如旧 `vendor.wifi_hal_legacy`、旧厂商 HIDL 节点）是否仍被注册、探测或存在空实现；也不能把 `dumpsys -l` 的 300 个服务数当成健康/无残留证明。
4. 缺新启动下 `getprop | grep init.svc`、`lshal -l`、`dumpsys` 服务/进程、`/vendor/etc/vintf` 与源码模块逐项对照的只读快照；不能在无人值守下删旧库/旧服务或清 vendor 声明。

## 3. 下一项最小只读验证（设备在线时，仍需主控/授权并保持静默）

- 同一启动采集：`lshal -l`（含 transport/arch/version）、`getprop | grep -E 'init\.svc|ro\.hardware|ro\.vendor'`、`ps -AZ`/`/proc/<pid>/maps` 摘要、`dumpsys -l`、`/vendor/etc/vintf/manifest*.xml` 与 PNO01 镜像静态清单对比；按真实消费者核对每个 Soong 原生服务与保留私有依赖，记录缺失/延迟/失败，不采隐私、不调用旧服务。
- 只有在同一快照证明某旧服务/库无消费者且可回退后，才另立最小原生清理候选；当前不改源码/镜像/sepolicy，避免误删指纹/SSC/camera 依赖。

## 4. 交付

- 本报告归档 `D:/capture/TB371FC-20261216-OpenCode/40-runtime/vendor-runtime-audit.md`，已同步 hub；未操作设备、未改产品树/镜像、未提交。
