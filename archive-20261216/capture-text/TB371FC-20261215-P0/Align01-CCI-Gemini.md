# TB371FC · CCI 源码重放

本地 66de0f2446217849ae6b81f19b3c80162d81eef3。只改 aosp17/kernel/unified/0007-i2c-qcom-cci-bus-recovery.patch 的补丁格式，未启用或更新实机驱动。原文件的块头与内容不符，修正后 git apply 及 GNU patch --fuzz=0 均可正反应用，重复施加会拒绝。
实机 CCI 模块及同机历史编译记录相符。历史源码在当前参数下的两次独立构建均得到 787f74ff761eb2c0e370ab79025b79ae87f924e6ec3f77f4cb549f3746d27532。与实机比较，剥离调试段后的 ELF 差异定位到 .note.gnu.build-id，未改写标识。复现记录在 D:/capture/TB371FC-20261215-P0/Align01/ 的 reverse-check.log、trial1.log、trial2.log、replay.tsv。
自检以存档 CCI 源码为准，替换错误块头，沿用标准补丁工具。正反检查及编译完成后才记录。尚未把此补丁加入 board-series，不把时钟错误恢复和超时写重放标为通过。
