# TB371FC 177 无 TF 开发启动

北京时间 2026-12-03，分支 exp/ack156-hardware-qualification。
176 复用 175b，153.847 秒进入 Android，DSI 等待到 185.312 秒。SurfaceFlinger 四次 SIGABRT，tombstone 报 no suitable EGLConfig found，每次 init 随后停止 Zygote。最后 SystemServer 完成启动，主机 264.72 秒见 boot_completed。
177 只将二阶段命令行 tb371fc_dsi_delay_ms 从 180000 改至 150000。两轮继续走相同的 system/vendor/data USB 校验，CDC 先恢复，内屏在 Android 交接前已连接，两轮未见 SurfaceFlinger SIGABRT。开机完成 245.25、245.21 秒，认证 ADB 223.55、223.86 秒。设置向导进入，实际屏幕和触控待现场确认。
镜像 D:/capture/test-177-ack-dsi-150s/tb371fc-android16-firststage.img，84230144 字节，SHA-256 cd5acb26e2155c33affdfdac597602b1230b582fd1272708eb116539d0a89ba0。
两轮均用同机认证 ADB 返回 A 槽 Fastboot。R2 沿用已刷镜像。最近 Fastboot 电压 3710 mV；recovery_a 保留 177。
证据见 docs/PORTING/BOOT-AND-USB-NATIVE-PLAN.md。之后可在保持同一镜像时单独验证主机看到首阶段 ready 到发令牌的延时，继续保留匹配 CPU/ready、NBD 哈希和回退。机内 UFS 独立启动尚待验证。
