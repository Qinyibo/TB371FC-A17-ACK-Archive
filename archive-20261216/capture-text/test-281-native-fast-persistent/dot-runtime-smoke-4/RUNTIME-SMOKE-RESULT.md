# 281 第四轮 · Android 运行态、看门狗和四扬声器
- 同一 281 镜像，认证 ADB 看到完整开机。Fastboot 重启应答 02:35:48.430703Z，首次采样 boot_completed=1 约 47.7 秒（精确值见 adb-live.jsonl）。回原 TWRP 后三块原始分区 SHA-256 一致。
- am start -W 可解析 Android Settings，命令返回 ok/WaitTime=102ms，但焦点仍为 NotificationShade 且 resumed 为 Lineage SetupWizard。两张截图同尺寸字节数，未据此标记 Settings 可见或真实触控通过。
- 背光当前 actual=102/255，Android 亮度命令可用；本轮未调节。qcom_wdt 已 active、timeout=30s，实际进程为 watchdogd-gsi（PID482，启动 interval 10s、margin 20s），不等价于发布版 watchdog 验收。
- Android media.audio_flinger/media.audio_policy 存在且公布 Speaker 端口；本轮没有得到 ALSA 声卡或 PCM 输出，也未播放。真机导出 FDT 的 ADSP remoteproc@17300000 是 disabled，Q6 子节点受父节点禁用；未找到 TFA9894/TFA98xx 实体节点。对照 test-246 原厂运行 FDT：/soc/i2c@884000 下 0x34/35/36/37 四颗 TFA 全部启用。
- 已在 FDT 副本成功编译、合并并逐节点对照 ADSP-only 主控实验 overlay：排序反编译差分仅 status disabled -> okay。没有改变声卡或功放，不打包、不上机。此前有失联需手工重插的历史，上机前需定位匹配 ACK 6.18.65 的实际 PAS 构建开关、默认固件名、同版本 ADSP 文件/内存资源/供应状态，并有可独立恢复路径。
