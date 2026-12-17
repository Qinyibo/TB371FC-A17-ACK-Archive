# TB371FC 225 · 用户 0 加密初始化

225 在 222 同一 Image、模块、命令行和 RAM FBE 载荷上，将诊断回退窗口延长至 30 秒。系统和 vendor 从 UFS EROFS 读取，实体 /misc 使用原生具名路径。
实机 vdc cryptfs init_user0 于内核 18.739285 秒返回 0。Zygote 和 adbd 开始启动。150 秒 DSI 诊断延时仍生效，SurfaceFlinger 两次 SIGABRT，随后 Zygote 被停止，尚未验收认证 ADB 或桌面。
候选 D:/capture/test-225-ack-fbe-user0/test-225.img，56905728 B，SHA-256 f22ae133dc871c07c16d7c0a98bb710fb7f77195987b0452bd712fc2e50de656。自动回同机 A 槽 Fastboot；试验前 vendor 和原 TWRP 已恢复，连同实体 misc 均通过整块哈希核对。用户 0 结果仅适用于 RAM 测试卷。
下一轮 226 在 Android 启动前尝试上同构建的背光、天马面板和 DSI，并观测认证 ADB、SurfaceFlinger 与系统启动。