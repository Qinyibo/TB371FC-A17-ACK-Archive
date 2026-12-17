# TB371FC 186 · 机内 /data 接续

提交 78a6824572f2df42fbc423672cb62005fdfdae44，exp/ack156-hardware-qualification。

- GSI 去掉原 USB 流程唯一指向 loop2 的 /fstab.tb371fc；init 和 vold 读取同一 vendor fstab。新 LineageOS metadata 密钥用独立目录，原厂目录保留。
- 186 system 和 vendor 重打并回读校验，沿用 185 boot。三份载荷通过开发 AVB 链离线验签，新分链与原机采用同样的索引位置 2。设备实际信任尚未验证。
- 文件 D:/capture/test-186-ufs-recovery-audit/SHA256SUMS。system.img 1,735,544,832 字节，vendor.img 541,409,280 字节。boot 仍在 D:/capture/test-185-ack-ufs-data-preflight/native-boot/boot.img。
- 回退材料在 6d979e8e7f564650ceb49050bd51c6403621a1f2 已核验，同机旧 v1.9.2 的 385 段完整匹配。实机未写入。下一步先测 183 和独立恢复，再上 186。
