# #MEDIA32 刷入与真机验收结果（2026-12-16）

## 1. 生效的写入路径（经 Gemini 复核）
- fastbootd 数据面三次失败（见 `flash-attempt1-failure.md`、`flash-attempt2-3-failure.md`），未完成写入。
- 改走同机原 TWRP 3.7.1_12-0（recovery_a）root ADB；Gemini 复核回复见 `gemini-fallback-response.txt`，结论：“可刷。批准改用 TWRP root ADB 方案……执行写入。”
- 已按 Gemini 建议在守卫脚本内做大小写不敏感 product 检查，并在 dd 后执行 `sync && blockdev --flushbufs` 再回读。

## 2. 写入与精确回读
- 候选文件：`D:/capture/TB371FC-20261216-OpenCode/MEDIA32/system-media32.img`
  - size 1,330,266,112 B；SHA256 `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
- `adb push` 到 TWRP `/tmp/system-media32.raw`（25.1 MB/s，50.553s）；设备端 `wc -c`=1,330,266,112、`sha256sum`=`c1861cbf...` 一致。
- 守卫脚本 `media32-write-system_a.sh`（本地 SHA256 `a23329d5...`，设备端同哈希）实测守卫全过：uid=0、serial=TB371FC-UNIT-A、slot=_a、product=tb371fc、verifiedbootstate=orange、twrp=3.7.1_12-0；`/dev/block/mapper/system_a -> dm-2`、dm/name=system_a、getsize64=1,330,266,112、getro=0、mountinfo 未挂载。
- `dd bs=1048576 conv=fsync` 写入 1,330,266,112 B；`sync && blockdev --flushbufs` 后 `head -c 1330266112 /dev/block/mapper/system_a | sha256sum` 回读=`c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`（`twrp-write-system_a.log`，WRITE_OK）。
- 启动后 Android root 只读再核：`head -c 1330266112 /dev/block/mapper/system_a | sha256sum` 仍为 `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`；`boot_a` 前 31,657,984 B 仍为 `3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`（QMP01，未动）。
- 回退基线仍保留：RC9 raw `D:/capture/TB371FC-20261210-A17-RC9/system.raw`（1,328,943,104 B，SHA256 `95238234...`）与 RC9 sparse `system.img`（SHA256 `c12a1eeb...`）。Gemini 确认分区尾随多出 1,323,008 B 不影响 EROFS 只读挂载，回退无需恢复原始分区大小。

## 3. 重启与运行态验收
- `adb reboot` 后约 25 秒 `sys.boot_completed=1`；`ro.boot.slot_suffix=_a`，`ro.zygote=zygote64`，`init.svc.media=running`。
- `ps -AZ | grep mediaserver64`：`u:r:mediaserver:s0 media 695 1 ... S mediaserver64`（PID 自启动后稳定，无重启）。
- `/system/bin/mediaserver` 与 `/system/etc/init/mediaserver.rc` 已不存在；`/system/bin/mediaserver64` 52,072 B、`media` 模式 0755、标签 `u:object_r:mediaserver_exec:s0`；`mediaserver32` 19,496 B 同标签；3 个新增 lib64 库标签 `u:object_r:system_lib_file:s0`；`mediaserver_dynamic.rc` 与 `hw/mediaserver.zygote64.rc` 标签 `u:object_r:system_file:s0`；`/system/xbin/su` setuid 位 `-rwsr-x---` (04750) 保留。
- `/data/tombstones` 共 64 个文件，最新仍是 12-15 的旧 tombstone，无新增；启动/logcat 无 `gralloc-mapper is missing`、无 mediaserver SIGABRT、无缺库/找不到 rc。
- 双路恢复：USB `TB371FC-UNIT-A` 与无线 `<LAN-IP>:41401`（mDNS 新端口）均在线，实测两路 serial/slot/boot_id 完全一致（同机同启动）。
- 说明：当前 SELinux 为 permissive=1 基线，日志中可见 permissive=1 审计 denied（其中一条来自诊断 `ls`，一条来自 NPDecoder-CL 的 tmpfs memfd 访问审计），均非本次阻塞错误；正式 SELinux 收口仍属 #42。

## 4. 静默无隐私媒体回归（原崩溃路径）
- 用不含音轨的 1920x1080 H.264 测试片 `1920x1080-h264-36.mp4`（`m4-venus/clips`，`soun` 0、`mp4a` 0），经 `app_process` 调 `MediaPlayer.setVolume(0,0)` + `ImageReader` Surface 走 mediaserver/NuPlayer 解码路径，不播放声音、不打开相机、不解锁、不访问用户数据。
- 结果（`mp-probe-surface.log`、`mp-probe-logcat.txt`）：`PREPARED duration_ms=1200 surface=true`；`POSITION_MS=100 PLAYING=false IMAGES=35`；`MEDIAPLAYER_OK`。logcat 显示 PID 695（mediaserver64）内 `CCodec`/`NuPlayer` 创建 `c2.v4l2.avc.decoder#214`、input/output block pool 创建 OK；mediaserver64 PID 仍为 695，无 SIGABRT，tombstone 数仍 64。
- 测试后已清理 `/data/local/tmp/mp_probe.jar` 与 `/data/local/tmp/mp_probe.mp4`。

## 5. 结论
- #MEDIA32 真机通过：原 32 位 mediaserver + 仅 64 位 mapper.minigbm 的 ABI 错配已在产品路径修复，当前运行 64 位 mediaserver64，静默视频解码路径不再触发 `gralloc-mapper is missing` SIGABRT。
- 后续：把产品配置改动 `TARGET_DYNAMIC_64_32_MEDIASERVER := true` 落盘 Git 记录并恢复 WSL 构建树临时移出的 `power/Android.bp`；继续推进 #47/#04 等。
