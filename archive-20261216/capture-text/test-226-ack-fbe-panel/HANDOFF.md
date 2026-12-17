# TB371FC 226 · 双 DSI 已提前就绪，自动回退未完成

9.919188 秒读到连接的 2944×1840 DSI-1，双链均绑定。24.636183 秒用户 0 在 RAM FBE 上再次通过，SurfaceFlinger PID 870 连续。Zygote 与 system_server 仍重启，USB 只有 CDC 日志，主机无认证 ADB。65 秒回退标记后 Android 仍在运行，151 秒复查仍无 Fastboot，回退根因待定位。

镜像 D:/capture/test-226-ack-fbe-panel/test-226.img，56905728 B，SHA-256 de8e0626d439254f2d6d1dbbc86967bee3de2bdceb020d24534c01603e10694d。
设备 TB371FC-UNIT-A 保留 226 recovery_a 与 219 临时 vendor。等原机 Fastboot 恢复后，使用本目录已校验的 vendor-operation.ps1 -Mode restore，回读校验 recovery、vendor 与 misc 后再启动新试验。