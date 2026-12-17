# TB371FC 交接 · 2026-12-04 · 212/213

研究分支 `exp/ack156-hardware-qualification`，提交 `ddf403d7a573a9e4c37fb18768d2c22d85bd7fc6`，已推送。

- MiniMax 最新完成 211 的 DT 修复和两个离线变体。212 独立核对其 DT 内容，使用 `/dev/block/by-name/metadata` 和 `ro,noload`。用 206 ACK 从恢复分区直启，Android 首阶段实测挂载机内 /metadata、/system、/vendor。/data 仍报 F2FS security xattr 缺失。
- 213 保持 212 的 DTB、ramdisk、cmdline，替换成 184 FBE Image。Android 在 10.625 秒成功只读挂载机内 F2FS /data，随后主动卸载以调用 vold。vold 在只读 /metadata 上无法创建 /metadata/vold/tb371fc。213 的现有 FBE 内核同时包含 F2FS 安全扩展属性和 inline-crypt、dm-default-key 等配置。
- 两轮仅刷 recovery_a，所有 UFS 实体节点由 ACK 保护为只读。已恢复原 TWRP，整分区 SHA-256 为 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。同机 A 槽、root ADB 在线。boot_a 的整分区回读保持接管时的 `123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626`。TWRP 独立把 /data 挂为 rw。对 /metadata 的目录探针明确使用 ro,noload，未读取密钥内容。
- 212 `D:/capture/test-212-ack-metadata-ro/test-212.img`，SHA-256 `62cd5e1dfcc4d275ec425c17febe6230d51c13326e5359b6f5ef2b3e9160eb52`。
- 213 `D:/capture/test-213-ack-f2fs-ro/test-213.img`，SHA-256 `5ca16497e530dc8a350b166a1464e0fecb5888b88947d8f06da1313a67d40171`。
- 接下来准备独立、可回退的可写 FBE 验证。当前只验证初次只读挂载。用户 0、可写加密数据、boot_a 普通启动和桌面未验收。MiniMax 的 211m 会写 logfs，未上机。211e 要有可采集的板载串口才有实测价值。本机 bootloader 的 fastboot boot 历史记录为 unknown command。
