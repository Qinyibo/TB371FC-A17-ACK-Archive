# TB371FC 192–194 · Android 已装入机内 UFS

提交 815f4222f39ff64920bb9a8062c06b0cdc3c3d15，exp/ack156-hardware-qualification。
192 已写入 A 槽 system/vendor/boot。system、vendor 已通过映射和底层物理范围读回。192 正常启动 14.719 秒回同机 Fastboot。193 加 CDC 后无字节。194 把已在 recovery 跑通的同一份 190 镜像经 boot_a 普通启动，仍约 15 秒回 Fastboot，无 CDC。原 TWRP 可从 bootloader 独立进入。设备上 system/vendor 是新版，未写 userdata、vbmeta 或 B 槽。
安装与回读日志在本目录和 D:/capture/test-193-native-first-stage-cdc/、D:/capture/test-194-known-ack-normal-boot/。下一轮查普通启动的设备树覆盖。