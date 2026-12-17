# TB371FC 209 只读复核

提交 5770e36ea70c1ae0c369bc2414b40b71de5bb690。设备 root TWRP 正常，A 槽，现场无刷写、擦除、重启和切槽。
207 的 mounted checkpoint 之后是 SELinux 无 F2FS security xattr handler，挂载为 EOPNOTSUPP（95），vdc 的 25 是进程退出状态。已有开启 CONFIG_F2FS_FS_SECURITY 的 ACK 内核，实机复测待执行。metadata uevent 为 PARTNAME=metadata，正式配置沿用 by-name/metadata。
主备 GPT CRC 通过、条目一致，A active/priority 3/retries 6/未成功/可启动。misc 的三条记录是 AOSP 系统空间标准结构。boot_a 前缀为 206，尾部按偏移逐字节匹配 202、199 和原厂零填充。尾部是否触发 ABL 仍无因果证据。
证据 evidence/android/ufs-native-209-cross-review.txt。