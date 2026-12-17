# TB371FC 原生 Vendor 的 SSC ELF 验证

2026-12-13，A17 trunk_staging。本目录仅记录传感器组件与图形库的编译和安装检查，尚未验收新 Vendor 整机。

- 同机 C208，4 KiB 内核，原系统 41 / 41 个硬件传感器。C208-ssc.sha256 为同机 ADB 实际读回，路径相对 /vendor。
- A17 产品 DeviceMaxPageSizeSupported=16384，DeviceCheckPrebuiltMaxPageSize=true。
- rules11.tsv 逐行列出 Soong 生成的检查目标。列依次为文件名、是否强制 16 KiB、是否允许未解析符号、是否检查 SONAME、检查用的共享库数量。17 项 SSC 豁免仅针对 4 KiB 页对齐。传感器服务本体、HexagonRPC 与 Mesa 均不豁免。
- initial-elf-checks.log 保留旧 EGL 的版本化导入报错。用原 Mesa 25.2.8 对象和 A17 对应产品的 Vendor libnativewindow 接口库重新链接，实际命令在 egl-llndk-link.txt。没有改写原始 ELF 或全局库。ssc-incremental.log 记录新增量三步。
- ssc-installed.log 核对 17 件逐字节未变。ssc-stage.elf.tsv 来自增量编译后安装目录的 81 个应用处理器 ELF，64 项满足 16 KiB，另外 17 项逐一校验同机散列。最终镜像仍需重新检测。
- release11.log 记录同批内核、模块与配置复验。重建 boot.img 的 SHA-256 为 58f5f9df3c1f60c34f3640c7d8504c53164e28269866b0f6702ead84dfc8a978。
