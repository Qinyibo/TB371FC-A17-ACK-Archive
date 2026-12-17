# 242 · ABL 普通启动的镜像头版本单变量对照

研究分支提交 b9ba64d0cfbdb01e93aa36e802198bd80f9d0592。产物路径 D:/capture/test-242-stock-boot-v2-version-control/test-242.img，SHA-256 58f3c04ede9ff5091c323647bf6b2cf8997818dbe81365b934fb232c8663b0b1。
仅把 237 boot v2 头偏移 0x2c 的字改为 216 同机普通启动阳性的 OS/SPL 字段。其余 96 MiB 字节一致。真机约 15 秒回 Fastboot，CDC 0 字节，无 ADB。独立 TWRP 验证实写候选且恢复后两个启动分区完整核对。末态原 TWRP A 槽 63%、充电中。
216 的被选中 DTB 与 237 的 qcom,msm-id 和 qcom,board-id 相同。普通 ACK 启动路径的实际 FDT/DTBO 合并结果以及 ABL 向 ACK 交接仍无正向证据。下次要使用独立早期实测信号。
