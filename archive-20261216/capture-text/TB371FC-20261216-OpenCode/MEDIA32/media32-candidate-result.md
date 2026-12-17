# #MEDIA32 候选镜像结果 · 基于在机 RC9 的 64 位 mediaserver 最小 EROFS 手术

- 时间：2026-12-16（会话 OpenCode-1216-A）
- 状态：**离线候选镜像已生成并完成静态核对，尚未送 Gemini 终审、尚未刷入任何分区**
- 设备：TB371FC-UNIT-A，A 槽，当前 `boot_a=boot-qmp01.img`（#04 已验证），USB+无线 ADB 正常。

## 1. 输入基线与回滚

- 机内 `system_a` 前 1,328,943,104 bytes SHA256 `9523823499aef5ada4ca084294a2984e904ae7a66321f289e1b0fe5b28fac3d0`，与 `D:/capture/TB371FC-20261210-A17-RC9/system.raw` 完全一致。
- 回滚镜像 `D:/capture/TB371FC-20261210-A17-RC9/system.img`（sparse SHA256 `c12a1eeb52e1c08812965482323e99ac7927c8a915364eea40f5dce832d199b5`）保留。
- 当前 AOSP 构建树已用 `TARGET_DYNAMIC_64_32_MEDIASERVER := true` 增量构建成功（`build-mediaserver.log`，BUILD_RC=0，49:29）；仅修改：
  - `device/lenovo/tb371fc/BoardConfig.mk` 追加开关（备份 `MEDIA32/BoardConfig.mk.orig`）；
  - 临时移出 `device/lenovo/tb371fc/power/Android.bp`（其依赖缺失的 `libperfmgr`，备份 `MEDIA32/disabled-power-Android.bp`；仅构建环境用，未进入候选镜像）。

## 2. 构建产物

- `out/target/product/tb371fc/system/bin/mediaserver64`：ELF64 aarch64，52072 B，SHA256 `cd24a46a270ba569c6396d8e962302dc81c981a0461c1c7080f5a2867ddfac89`
- `out/.../system/bin/mediaserver32`：ELF32 ARM，19496 B，SHA256 `7abe99d228a19461a8bf62819f722351ab10349db86fd83f094a946c67657bfc`（与 RC9 `/system/bin/mediaserver` 逐字节一致）
- 64 位新增依赖库（RC9 原本缺失）：
  - `lib64/libmediaplayerservice.so` 1492552 B SHA256 `c11ae194b68c2bf26f420f06fa56864ac515489efe40f064fc5be807fa02d9a0`
  - `lib64/libresourcemanagerservice.so` 353312 B SHA256 `f44a0e011644313f0ec79e1cc52b0a77e26235267021f48d0427f825d4bb8540`
  - `lib64/libstagefright_httplive.so` 549664 B SHA256 `838238f7947e21d2af07cbd90e68f8c24baac8d8bcad53bbd0aa5d388fde3c91`
- init rc：
  - `system/etc/init/mediaserver_dynamic.rc`（import `/system/etc/init/hw/mediaserver.${ro.zygote}.rc`）
  - `system/etc/init/hw/mediaserver.zygote64.rc`（service media `/system/bin/mediaserver64`；本机 `ro.zygote=zygote64`）
  - `system/etc/init/hw/mediaserver.zygote64_32.rc`（备用 32 位；`/system/bin/mediaserver32`）

## 3. 64 位依赖闭包/ABI 核对

- `media64-deps.txt`：从 `mediaserver64` 递归遍历 179 个 ELF，缺失 NEEDED 仅 9 个，均为设备 `/apex` 已存在库（不是 system/lib64 缺口）：
  - `/apex/com.android.i18n/lib64/libandroidicu.so`、`libicu.so`
  - `/apex/com.android.runtime/lib64/bionic/{libc.so,libdl.so,libm.so,libdl_android.so}`
  - `/apex/com.android.tethering/lib64/libcom.android.tethering.connectivity_native.so`
  - `/apex/com.android.os.statsd/lib64/{libstatspull.so,libstatssocket.so}`
- 3 个新增 system/lib64 库以外的所有 176 个依赖库均与 RC9 现有 `/system/lib64` 哈希相同（无额外库漂移）。
- `media64-symbols.txt`：以 RC9 `/system/lib64` + 新库 + 上述 9 个从设备只读拉取的 APEX 库（定义池 169120 符号）解析：
  - `bin/mediaserver64` 未定义 40，missing_strong 0 / weak 0
  - `libmediaplayerservice.so` 未定义 776，missing 0/0
  - `libresourcemanagerservice.so` 未定义 255，missing 0/0
  - `libstagefright_httplive.so` 未定义 296，missing 0/0
  - `TOTAL_MISSING_STRONG 0`。

## 4. 候选 EROFS 镜像与核对

- 镜像：`D:/capture/TB371FC-20261216-OpenCode/MEDIA32/system-media32.img`
  - size 1,330,266,112 bytes
  - SHA256 `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
  - `mkfs.erofs -z lz4hc,9 -b 4096 -U d392d8bb-... --file-contexts <RC9 plat_file_contexts>`；无 sparse（raw EROFS）
  - `fsck.erofs` 通过；superblock features 与 RC9 相同（`sb_csum mtime xattr_filter 0padding`），UUID 相同，blocks 324772（RC9 324449），inodes 4415（RC9 4409），镜像比 RC9 增大 1,323,008 B，远小于 system_a/super 剩余容量。
- 与 RC9 原镜像的完整挂载级对比（`rc9-vs-media32-fullstat.txt`，比较所有路径的内容 SHA256/uid/gid/mode/SELinux/符号链接目标）：
  - `ref_entries=4408 cand_entries=4414`，`added=8 removed=2`，`common_metadata_content_selinux_diffs=0`
  - 仅新增上述 8 个预期文件（mediaserver32/64、3 libs、3 rc），仅删除旧 `system/bin/mediaserver` 与旧 `system/etc/init/mediaserver.rc`。
  - 注意：fsck 解包会丢失 `system/xbin/su` 的 setuid 位；已从 RC9 挂载核对后恢复 `04750` 再重打包，最终挂载对比已无差异。
- SELinux 标签（挂载候选镜像 getfattr 实测）：
  - `/system/bin/mediaserver64` → `u:object_r:mediaserver_exec:s0`（uid 0 gid 2000 mode 0755）
  - `/system/bin/mediaserver32` → `u:object_r:mediaserver_exec:s0`
  - `/system/lib64/libmediaplayerservice.so` → `u:object_r:system_lib_file:s0`
  - `/system/etc/init/hw/mediaserver.zygote64.rc` → `u:object_r:system_file:s0`

## 5. 计划刷入与后续（待 Gemini 终审）

- 设备为动态分区：`/dev/block/by-name/super` 12,884,901,888 B，`/dev/block/mapper/system_a` 9,932,111,872 B，候选 1.33 GB 可容纳；`ro.boot.veritymode` 为空（未见 verity 强制拦截）。
- 仅在 Gemini 明确批准后执行：
  1. `adb -s TB371FC-UNIT-A reboot fastboot`（fastbootd），确认 fastbootd 设备 TB371FC-UNIT-A 与 `getvar current-slot=a` / `partition-size:system_a` / `is-userspace=yes`。
  2. `fastboot -s TB371FC-UNIT-A flash system_a D:/capture/TB371FC-20261216-OpenCode/MEDIA32/system-media32.img`（或确认 sparse 方式等价）；只刷 `system_a`，不动其他分区。
  3. 重启后验收：`ps -AZ | grep mediaserver` 应为 `/system/bin/mediaserver64` 且 `u:r:mediaserver:s0`；无 `gralloc-mapper is missing`、无 mediaserver SIGABRT；`dmesg/logcat` 无 init 找不到 rc/缺库/SELinux 拒绝；静默无隐私媒体回归（不播放声音、不碰用户数据）。
  4. 失败回退：fastbootd `fastboot -s TB371FC-UNIT-A flash system_a D:/capture/TB371FC-20261210-A17-RC9/system.img`（回滚 sparse SHA256 `c12a1eeb...` / raw `95238234...`）。
- 尚未执行刷入；`#MEDIA32` 仍保持活跃声称待终审。
