# TB371FC 201–202 · R108 普通启动交接

提交 85d6f38a32daab09ca8095596b498112a5dffbc2。
201 由 boot_a 进入原厂 4.19 R108，USB CDC 正常。内核里 CNSS 绑定，交接保护按设计阻止 kexec。观察期无自动 Fastboot，Windows 仍显示 COM3。原 TWRP 保留在 recovery_a，dtbo_a 是原件；boot_a 为 201，system/vendor 为已写入的 192 EROFS。
202 离线仅禁用首阶段设备树的 CNSS，已按同机实际 overlay 复核。
80,211,968 字节，SHA-256 aa309bb342d7ab90aa72ecb0c9a1f23c60dae2de16ba62f825848506596500fa。
同机重新进入 bootloader Fastboot、预检通过后，运行本目录 device-r1/run-202.py。脚本仅写 boot_a，见专属就绪标记才发送触发，从板上 EROFS 实测 system、vendor。