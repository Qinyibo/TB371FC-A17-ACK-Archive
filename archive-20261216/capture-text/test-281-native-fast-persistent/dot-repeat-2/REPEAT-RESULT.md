# 281 第二轮 · 同镜像复现
2026-12-05，北京时间。沿用 281 镜像及同一机内加密测试卷，未进行格式化。仅临时写入 A 槽 boot_a 与 dtbo_a，原 TWRP 保留。
- Fastboot 重启应答到认证 ADB 第一次采到 boot_completed=1 为 45.54 秒（首轮 47.42 秒）；内核 uptime 31.03 秒。两轮用同一时间基准，不能由两次采样归因性能差异。
- 新 boot ID 下，加密 F2FS 和实体 metadata 挂载，PIN 前 CE 不可读，验证后 CE 可读；CE / DE 两份摘要与首轮完全一致。原始凭据没有记录进本报告。
- USB ETW 同口：重启应答后 31.62 秒出现 Android 复合接口 1d6b:0106，无 1d6b:0104 的早期枚举；63.76 秒见 Fastboot。继续回到原 TWRP，独立重新读取 boot_a、dtbo_a、recovery_a，三项 SHA-256 全部匹配。
- 面板枚举 60/120 Hz、DRM connected、截图与触控设备在。未执行物理触控、真实 120 Hz 帧时序、拔线冷启动或 SELinux enforcing 验收，运行仍为 Permissive。
- 下一项离线取证：281 内核日志已重现 poweropt-service 为 vendor_file/缺少域转换（16.57 秒）；它是独立的服务配置问题，不等于整机 enforcing 唯一根因。先复核 258 的严格 CIL 输入和 AIDL 安全 HAL 域，不能直接切 enforcing，也不能为此关闭 neverallow。
