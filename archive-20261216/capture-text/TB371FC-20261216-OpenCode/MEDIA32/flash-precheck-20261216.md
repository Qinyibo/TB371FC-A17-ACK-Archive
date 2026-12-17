# #MEDIA32 刷入前现场核对与 Gemini 终审记录（2026-12-16）

- 设备：`TB371FC-UNIT-A`，`tb371fc`，A 槽（`ro.boot.slot_suffix=_a`），`ro.boot.verifiedbootstate=orange`（已解锁，非锁定态），`ro.boot.veritymode` 为空，`sys.boot_completed=1`，`ro.zygote=zygote64`。
- 当前系统：mediaserver 仍在跑（`u:r:mediaserver:s0 ... mediaserver`），USB 与无线 ADB 双路同一台同机同启动，无线 `<LAN-IP>:39249` 返回同序列号 `TB371FC-UNIT-A`、`_a`、`boot_completed=1`。
- 供电/温度（mm8013）：capacity=91%，voltage_now=4247000 uV，current_now=128000 uA，temp=175（17.5 ℃），status=Discharging；满足常规 ≥10% 且 ≥3650 mV。
- 候选镜像：`D:/capture/TB371FC-20261216-OpenCode/MEDIA32/system-media32.img`
  - size 1,330,266,112 B
  - SHA256 `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
- 精确回退镜像：`D:/capture/TB371FC-20261210-A17-RC9/system.img`（RC9 sparse）
  - size 1,328,939,304 B
  - SHA256 `c12a1eeb52e1c08812965482323e99ac7927c8a915364eea40f5dce832d199b5`
  - 基线核对：机内 system_a 前 1,328,943,104 B SHA256 `9523823499aef5ada4ca084294a2984e904ae7a66321f289e1b0fe5b28fac3d0`，与 `...RC9/system.raw` 一致（`system-a-backup-verify.txt`）。
- 目标操作：仅进入 fastbootd 刷入 `system_a`，不动 boot_a、vendor_a、dtbo、B 槽、bootloader、misc、GPT、/data、/metadata、super 整盘。
- 计划命令：
  1. `adb -s TB371FC-UNIT-A reboot fastboot`
  2. `fastboot devices`、`fastboot -s TB371FC-UNIT-A getvar current-slot`、`getvar is-userspace`、`getvar partition-size:system_a`（核对 TB371FC-UNIT-A、a 槽、fastbootd）
  3. `fastboot -s TB371FC-UNIT-A flash system_a D:/capture/TB371FC-20261216-OpenCode/MEDIA32/system-media32.img`
  4. `fastboot -s TB371FC-UNIT-A reboot`
- 精确回退命令（若启动异常/缺库/init rc/SELinux 拒绝）：进入 fastbootd 后
  `fastboot -s TB371FC-UNIT-A flash system_a D:/capture/TB371FC-20261210-A17-RC9/system.img`，然后 `fastboot -s TB371FC-UNIT-A reboot`。
- Gemini 终审回复：`<HOST-HOME>/AppData/Local/Temp/opencode/gemini_media32_final_response.txt`，明确结论“最终结论：可刷。允许现在执行 fastbootd 刷入 system_a。”；逐项通过依赖闭包/ABI、EROFS 重打包元数据与 setuid 保真、SELinux 标签、动态分区/AVB/刷入命令与回退。
- 刷后验收：`ps -AZ` 应见 `/system/bin/mediaserver64` 且 `u:r:mediaserver:s0`；无 `gralloc-mapper is missing`、无 mediaserver SIGABRT、无 init 找不到 rc/缺库/SELinux denied；静默无隐私媒体回归；不播放声音、不解锁、不碰用户数据。
- 风险：快速启动/刷写中断、镜像大于 fastboot max-download-size（现代 fastboot 自动分片；必要时转 sparse 等价镜像）、AVB 未启用 verity；异常按上述 RC9 sparse 精确回退。
