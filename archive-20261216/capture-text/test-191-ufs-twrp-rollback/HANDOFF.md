# TB371FC 191 · 独立恢复验收

提交 d41b0b9ab9712964670937692b83437382baaf60，exp/ack156-hardware-qualification。
同机原 TWRP root ADB 实测写回原厂 vendor_a 整分区和 system_a 的候选覆盖范围，bootloader 实测写回同机原 boot_a。第三次进入原 TWRP 的 boot ID 已变化，各目标和 recovery_a 读回哈希一致。原始记录在本目录，具体镜像、偏移、范围与 SHA-256 见 Git 的 evidence/android/ufs-native-191-exact-restore.txt。
独立恢复已取证，192 另行记录正式 UFS 安装与启动。