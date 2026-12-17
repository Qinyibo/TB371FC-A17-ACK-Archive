[[TB371FC-M1-REPORT]] 原生 Perfetto
沿用 24c87f97c 的 BTF 和 896f641cc 的配置，内建 VSOCKETS，不启用虚拟传输。无删项。ACK 6.18.65 Clang r596125 Werror 通过，5 条已有 modpost 警告。16,179 旧导出未变，147 个模块的 8549 项符号版本通过。固定工具链的配置重放与实机相同。未做整包独立冷编。
boot-perfetto122.img 64,135,168 B 精确回读 SHA-256 37f146cb316808ccfc0203c012e9436870b27e96d67a4fd298001152593d047e。vendor Thermal01 未改，DTB 与 ramdisk 相同。真机 Bootloader reboot 至 ADB 25.719 秒，早挂载 3 ms，非断电测试。
5672b971-027d-47b6-877a-ef77278ab007 / RUNNING_UNLOCKED / A successful=1。traced=1418 traced_probes=1413，linux.sys_stats 与 linux.ftrace 在位。实采 2.5 秒 CPU 0–7 各 13 个样本。Windows ADB 对裸流改行尾，改为设备端 base64 传输再用 A17 aprotoc 解码。AOSP cpustatsd stable pid=1397，八核消费位置和生产位置均增长。真实日志在 perfetto122-live。
Wi-Fi IPv4、蓝牙 ON、41 传感器、USB ufp、Thermal HAL Ready。仍需解决 fuseMedia、dmabufStats 与遗留重启服务。未切 enforcing。电脑口熄屏 28% 3815 mV -333 mA，未测试外部 PD。
本地提交 ed78d574074cbb704b54c1a14573d06d1ba3f4fe
