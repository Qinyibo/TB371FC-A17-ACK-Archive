# TB371FC 184 · Android 首阶段机内启动

提交 3f96672053e83d3d177fc6ec0a3369b0b848bad7，exp/ack156-hardware-qualification。

- 完整 ACK Image、模块、配置和 Module.symvers 编译通过。boot.img 已装入 Android 16 官方 ARM64 静态首阶段 init、UFS fstab、同次构建的天马和背光模块。boot v2 解包逐件相同，模块 CRC 与内核匹配。
- 镜像 D:/capture/test-184-ack-ufs-fbe/native-boot/boot.img，51,593,216 B，SHA-256 6de14c13df5afb0d32b8b9a80cb1fa3aa7f4cf8b1b94f9b07987001a43f010b1。
- 尚未上机。183 直启只读探针仍是第一项实测；当前真机 TB371FC-UNIT-A 在 A 槽 bootloader Fastboot，3687 mV。原 TWRP 与 Android 机内分区未写入，TWRP fastbootd 此前 USB 掉线。
- 后续接上 Android 第二阶段的数据卷，原 vendor 的 init.target.rc 仍明确读 fstab.qcom，其中包括原厂 wrappedkey_v0 和旧 ext4 逻辑分区。新卷需独立验证。老 A/B vbmeta 与 182 产物的 AVB 安装也仍待实机验证。
- 证据 evidence/android/ufs-native-184-first-stage.txt，完整本机产物、构建命令和两版 init 审计见 D:/capture/test-184-ack-ufs-fbe。
