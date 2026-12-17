# TB371FC 185 · 机内 UFS 数据卷预检

提交 97c1f1f6772cdb391c21f0dc8fe61dbfc3f525a7，exp/ack156-hardware-qualification。

- 首阶段 DT 和 ramdisk 现均挂载 /metadata。vendor 的 fstab.qcom 用于新 F2FS /data 卷，配置 v2 文件加密和软件 metadata 加密，无自动格式化。原厂的五条旧 ext4 首阶段记录已移除。
- 185 boot 与 vendor 解包回读通过。其他 2,605 个普通文件的内容 SHA-256 一致，2,791 个条目的属性与 SELinux 标签一致。旧 182 输出和 system 不变。
- 185 的 boot、vendor 和 182 system 走同一套开发 AVB 离线校验。无本机板级签名信任证明。
- 产物 D:/capture/test-185-ack-ufs-data-preflight，完整 SHA-256 见 SHA256SUMS。185 的 boot 为 51,593,216 B，vendor 为 505,880,576 B。证据 evidence/android/ufs-native-185-data-preflight.txt。
- 真机未写入。先做 183 直接启动的只读取证；随后验证独立恢复、核对实际覆盖的 system 原镜像和板级 AVB。在授权入口单独初始化新卷并验冷启动。
