# TB371FC 175 / 175b 无 TF 开发启动

北京时间 2026-12-03。分支 exp/ack156-hardware-qualification。
175 和 175b 在同机连续两轮实测 system 边收边校验。system 暂存约 53.2 秒，对比 174 的 73.35 秒。175 在 Android 运行后读回完整 loop0，SHA-256 与主机原件一致。同次用 ramdisk BusyBox 证明 pipefail 生效，tee 遇写失败整管道返回 1。
175b 同时观察三个本机 ADB 服务，认证 ADB 224.86 秒，boot_completed=1 263.69 秒。system_server、SurfaceFlinger 两次取样稳定，前台 LineageOS 设置向导。Android 初阶段之后波动抵消了一部分暂存收益。现已回同机 A 槽 Fastboot，recovery_a 留 175b，3717 mV。
175b recovery 路径 D:/capture/test-175b-ack-usb-stream-sha/tb371fc-android16-firststage.img，84230144 字节，SHA-256 5887a1619133398f26360a82dbc24bd4d388595e9f4bcadbf62cfbfb40f0e628。
175 只读取得当前整个 boot_a 的 SHA-256，已与本机原有 KB53 PS5169 包内的回退件匹配。UFS 持久启动仍待验证。
证据索引见 docs/PORTING/BOOT-AND-USB-NATIVE-PLAN.md。接续先检查 Android 从 init 交接到开机完成的时间，分辨 DSI 180 秒诊断等待、框架和旧 vendor 探测的影响。
