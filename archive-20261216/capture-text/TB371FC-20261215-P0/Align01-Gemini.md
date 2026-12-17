# TB371FC · 统一内核与实机差异

本地 25fe0c0242c096d947a813d7bf73c2d25ff759d6。主机记录在 D:/capture/TB371FC-20261215-P0/Align01/，WSL 工作目录为 /mnt/aosp17/tb371fc-p0-clock-1215/align01。
树内电源系列只保留 0002 重现 fc6688affc55 的旧 TCPM，合入 0003–0009 后定向编译与双目录全量冷编均为 0df36908d75176b91800b8d1c994b6ce253e453532e11e8140971593d1962d0b。删除过期的一行哈希，标准 release.sh 核查通过，同名旧模块被拒绝。未改驱动或校验逻辑。
canonical-release 和 second-release 使用 SD02 的 116 个运行模块名作覆盖检查。内核、导出表、模块、boot.img 一致。boot.img 为 31608832 B，SHA-256 be6f50d892a50d084a5d5c54c8d65dbfbd895d46f0fb65c780d92bfb42ec27bf。290 项配置零阻断，47 项待审。SS03 的 119 项清单做反例时会被拒绝，缺 3 个 USB 模块且 5 处 Build ID 不同。禁止将这份 116 模块版本刷入 SS03。
板级提取器核对本机归档 55 + 128 项通过。旧 m4_cam_fp61/vendor10/Android.bp 多 12 个 Goodix/QSEE 定义，原有 12 豁免不能当授权。当前 31 个相关 ELF 实机哈希吻合，9 个仍有 4 KiB 阻断。原厂指纹库 SONAME 为 libfingerprint.default.so，原名和 AOSP 示例模块存在冲突。Review/vendor-inputs-strict.patch 仅供后续整图复核，保留既有 17 个 SSC 豁免，未新增豁免。门禁与运行结果分开。
自检以锁定的板级源码和实际运行模块为准，原生构建流程未增设脚本或常驻服务。完成事件为两份 SHA256SUMS 和实际文件一致，反例见 negative.log、ss03-negative.log。新驱动候选与前述提交分开，未刷机。
