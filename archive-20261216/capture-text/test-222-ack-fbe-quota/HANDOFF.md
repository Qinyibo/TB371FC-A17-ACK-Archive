# TB371FC 222 / 224 · F2FS 配额与 ramoops 对照

222 沿用 223 的实体 /misc、机内 system/vendor 和 RAM 加密 /data。实机在 10.866830 秒挂载 dm-49，223 的 F2FS 配额 -ESRCH 未再出现，10.909089 秒 prepareCheckpoint 返回 0。14 秒后自动回 Fastboot。用户 0 和实体持久化未验。

222 可刷 boot v2：D:/capture/test-222-ack-fbe-quota/test-222.img
56,905,728 B，SHA-256 d17912bb4354a44eda6f5a487a06cd036c2d5b00c91c640c460353474978634c。

224 已知能启动的 ACK 在 2.931193 秒写入唯一 printk 标记，自动回 Fastboot，再用同一镜像启动。第二轮在写新标记前已完成 ramoops 读取，没有旧记录。此重启链不能用 pstore 的阴性结果推断 ABL 与 ACK 交接。板载 UART 尚未接入。

设备原 TWRP、vendor 与实体 misc 回读哈希已核对。仓库提交记录相对路径 evidence/android/ufs-native-222-quota-224-pstore.txt。下一轮 225 延长观察至 30 秒，临时把该诊断 DTB 的 recovery 复位结果也指向 Fastboot，保留 Android 用户 0 的真实成功或失败。