# TB371FC 交接 · 2026-12-04 · 219–222

分支 exp/ack156-hardware-qualification，提交 b4c5d2a7f7ba616f3c94140a299a398e5d5a3f4c 已推送。

- 220 在真机用软件密钥和 dm-default-key 对空白 RAM loop6 成功格式化 F2FS。vold 在最终挂载前等 Boot Control。221 只加 062 验过的 RAM misc，已从 dm-49 挂载，mount_all late 返回成功、进入 post-fs-data。内存卷用于验证路径。实体持久 FBE 和用户 0 仍待实测。
- 221 的 F2FS quota 报 -ESRCH；ACK c22205f 的 f2fs 用 QFMT_VFS_V1，当前配置缺 QFMT_V2。222 的 olddefconfig 已确定仅增加启用 QFMT_V2 与其选中的 QUOTA_TREE。WSL 222 完整编译运行中，unified exec session **42099**，日志 D:/capture/test-222-ack-fbe-quota/compile.log，ext4 Kbuild 目录在同目录 kernel-out.txt。先轮询原会话，不要重新开同一构建。产物证据留本机。
- 实机末态 TB371FC-UNIT-A，A 槽，原 TWRP root ADB。recovery_a 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7，boot_a 123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626，vendor_a b08b1c213f00078be587f28bfeed298f2db80f1e36f463d266d28f38d25cd016，均为各自完整分区哈希。vendor 已按物理范围和 mapper 独立校验，super 元数据哈希未变。ACK 实机护栏锁了 6 LUN / 97 块节点。两轮没有写实体 userdata、metadata 或 misc。
- vendor 后续交叉检查：现用 186 镜像含 vendor.boot-hal-1-1 和两个 HIDL 声明，64 位 impl 链接 libboot_control_qti.so。该库包含 ReadDefaultFstab 和 failed to find /misc partition；现有 vendor fstab 的 /misc 是旧 /dev/block/bootdevice/by-name/misc。下一轮分开验证 AOSP 实际设备名和 HAL 是否能在物理只读 misc 下注册，然后收敛正式 Boot Control 实现。不要给物理 misc 写诊断标记。
- MiniMax ABL 审计复核：同机 11-20 原始日志明确是 fastboot boot 在下载后 unknown command；参考源码命令受宏控制，仍会调用 LoadImageAndAuth。参考 libavb 在 VERIFICATION_DISABLED 路径会读取整块。214 原实测只排除了清理旧尾巴能解决问题。当前 ACK DT stdout 是 0x988000，ok；原厂参数所用 0xa90000 节点在当前 ACK DT 中 disabled。COM7 是诊断内核自己的 USB CDC。普通启动需要实际 UART 接口或其他早期独立观测。
- 本机原始证据 D:/capture/test-219-ack-fbe-scratch-data/、test-220-ack-fbe-scratch-data/、test-221-ack-fbe-scratch-misc/。221 recovery 57393152 B，SHA-256 ee63c60eb2156d1a17be23f0472606327603c38876d0a8820832a344e20939a8。诊断 vendor 输入/回退均有 SHA，不能代替正式 vendor。
