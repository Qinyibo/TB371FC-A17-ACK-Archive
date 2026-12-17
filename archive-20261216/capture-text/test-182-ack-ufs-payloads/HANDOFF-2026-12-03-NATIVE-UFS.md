# TB371FC 机内 UFS 启动交接 · 2026-12-03

研究分支 exp/ack156-hardware-qualification，提交 dc4954045ad5ebda657ea15efa587c16c2bb2004。
正式路径为 bootloader 直接加载 ACK，并从机内 UFS 逻辑分区挂载 Android。USB 和 TF 卡只用于开发和救援。

- 180/183 已离线打包。183 是可校验的 ACK boot v2 只读探针，直接由 bootloader 加载；尚未刷机。文件 D:/capture/test-183-ack-direct-ufs-probe/tb371fc-direct-ufs-probe.img，SHA-256 6851a0e8b0a2a3a2c2401b667560d921ff74a51e6712325d9aeef8f6fb669852。
- 181 真机使用原 TWRP 进入 fastbootd，确认 A 槽逻辑分区，但只读查询反复 USB 错误 31。最终已回 bootloader Fastboot。原 TWRP 留在 recovery_a。未写逻辑分区。最新复核电压 3688 mV。
- 182 已生成 system.img 和 vendor.img 并离线验证签名和哈希树。分区容量足够，无需调整 super 布局。开发签名仅用于离线证明。大文件仍在 D:/capture/test-182-ack-ufs-payloads/images/，完整 SHA-256 见 SHA256SUMS 与 chain.sha256。
- 已生成 DT 和 ramdisk 的 UFS fstab。F2FS 加密相关三个内核对象已编译。新 /data 和完整稍后验收。
- 下一轮先测 183 和独立回退，再接正常 Android init、板级签名链及数据卷。实机冷启动验收前，不把离线镜像计入真机通过。
- 仓库进度 docs/PORTING/UFS-NATIVE-BOOT-AUDIT.md，证据 evidence/android/ufs-native-180-183-proof.txt。
