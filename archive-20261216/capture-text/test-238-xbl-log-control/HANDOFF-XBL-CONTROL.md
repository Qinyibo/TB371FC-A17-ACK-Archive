# TB371FC 238 · 同机固件日志阳性对照

提交 edc77b67024ed92d69fbef0ee6387d9b2f4a4b05，研究分支 exp/ack156-hardware-qualification。

238 以 231 的 ACK 内核和命令行启动，新增原厂 DT 同址 0x80880000:0x14000 的只读固件日志探针。镜像 D:/capture/test-238-xbl-log-control/test-238.img，SHA-256 bf91d308adffe932ec0437c9cca9cc2be5aeba52c038bbb91b7e09d861f1f5d1。

真机经 Fastboot 从 recovery_a 启动，主机核验 CDC 的 81,920 字节与设备哈希一致。当前日志含 Booting Into Recovery Mode、recovery_a 实际加载、橙色确认和 Exit EBS。此轮还出现 vbmeta HASH_MISMATCH 与 kernel 段没有 appended DTB，ACK 仍成功启动。原 TWRP 已恢复且回读通过。证据与脚本留在上述 D:/capture 目录，固件原始日志只留本机。

下一步确认普通启动失败后，立即运行同一读取器能否获得上一轮内容，并同步抓 Windows USB 总线证据。尚未定位 237 普通启动根因。
