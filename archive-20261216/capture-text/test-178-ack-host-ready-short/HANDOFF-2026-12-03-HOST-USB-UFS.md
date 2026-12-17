# TB371FC 无 TF 178 与当前 UFS vendor

北京时间 2026-12-03，分支 exp/ack156-hardware-qualification。
177 DSI 等待从 180 秒改至 150 秒，两轮 245.25/245.21 秒开机完成。178 沿用设备已刷 177 及同三份 USB 载荷，无新刷写。本机采集器仅将见到 R108 ready 后最短延时从 6 秒改 1 秒，ready 到发送由约 9.96 秒到 4.78 秒。认证 ADB 219.16 秒，boot_completed=1 为 240.91 秒，前台 LineageOS 设置向导。此主机延时结果待第二次复验。
178 同次只读核对实体 super 的 metadata 和 vendor_a 连续范围 11978932224+899739648。当前 vendor SHA-256 69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65，匹配 v1.9.2 交付清单。R5 原包的 385 个分片和五个逻辑分区内容已逐项核验，但 R5 vendor 与当前设备不同，需寻找或读回与当前匹配的回退件。bootloader Fastboot 也不支持查询两个逻辑分区，无写入 super/system/vendor。
设备最后为同机 A 槽 bootloader Fastboot，3708 mV。recovery_a 仍是 177，镜像 D:/capture/test-177-ack-dsi-150s/tb371fc-android16-firststage.img，SHA-256 cd5acb26e2155c33affdfdac597602b1230b582fd1272708eb116539d0a89ba0。
参阅 docs/PORTING/BOOT-AND-USB-NATIVE-PLAN.md 与 UFS-NATIVE-BOOT-AUDIT.md。继续时先复验 178 的主机延时，再独立核对设备端令牌后的 12 秒等待。当前设备没有可确认的 Android 充电功率。
