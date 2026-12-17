# TB371FC 229 R2 · 无 TF 卡开机与失联

- 229 使用 recovery_a 启动 ACK 6.18.65，机内 UFS 提供 Android 16 system/vendor，试验 /data 为 RAM 加密卷。
- 228 已让 ueventd 在冷启动设置内屏背光写权限。229 R2 仅在 RAM 诊断 PDB 路径增加目录遍历权限，未操作物理 FRP。
- 设备 uptime 50.61 秒确认 sys.boot_completed=1，动画已退出，同一组框架 PID 持续至 110.63 秒。CDC 在 111.03 秒结束，ADB 同时消失，Fastboot 未枚举，原因未定。
- 设备最后确认的写入为 229 recovery 与 228 vendor。当前阶段等待同机 Fastboot 可用，再走已经实测通过的回退和读回。
- 正常 boot_a、持久 /data、桌面实拍及稳定性待验。229 R1 首次冷启动记录间歇 EROFS 读取错误，随后从原 TWRP 读回的完整系统镜像范围与主机对应镜像一致。
- GitHub 研究分支 exp/ack156-hardware-qualification，提交 8a206e0。证据文件 evidence/android/ufs-native-229-scratch-pdb-erofs.txt。

## 2026-12-04 17:36 恢复

用户再次看到启动动画。认证 ADB 确认是同机的新 ACK 启动，随后从 ADB 回到同机 A 槽 Fastboot，测得 4.057 V。恢复了原 TWRP 和试验前 vendor_a，整块回读均与备份一致。boot_a 和 misc 也与基线一致。最后停在原 TWRP，电量 65%，状态 Charging。历史失联原因未定。GitHub 提交 14719ca。
