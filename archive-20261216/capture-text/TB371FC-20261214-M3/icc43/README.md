# ACK 6.18.65 · 启动时两条 debugfs 告警

实机 Boot20 + Vendor21，启动 ID 57dfca7f-236c-40be-b12c-a6f62e87762f。[同机证据](device.log) 捕获两条完全相同的告警，内核 warn_count=2，tainted=4608，含 WARN (512) 与树外模块 (4096)。保留已核准模块时不能要求 tainted 必须为零。

[核验结果](results.log) · [源码改动](no-write-client.patch) · [代码风格](checkpatch.log) · [核验程序](check.py)

- 驱动是 ACK 自带的互连调试客户端。drivers/interconnect/debugfs-client.c 与 fs/debugfs/file.c 在本地 c22205f6c 原始树和当前内核一致。第 16 行主动定义 INTERCONNECT_ALLOW_WRITE_DEBUGFS。测试客户端为 src_node 和 dst_node 请求 0600，而 fs/debugfs/file.c:1078 对任何可写字符串都发出告警并拒绝创建。正式设备不需要手动投票的测试入口。
- 从已验 Boot20 解出的内核与本地 base01 的 Image.gz 逐字节一致。按 System.map 查直接调用，偏移 +0xa0 与 +0xbc 的返回点恰为实机 +0xa4 和 +0xc0。与启动过程中的其他总线、调频、USB 和 Wi-Fi 故障没有证据联系。
- 仅删一条源文件宏定义及空行，沿用原有禁用分支。没有改动 debugfs 本身、告警级别、ICC 正式带宽或全局配置。两棵现成 M3 输出树各自通过私有挂载在独立目录增量编译该对象，-j12 -Werror，按内核 Makefile 相同顺序用 ld.lld -r 检查 core、bulk 和 debugfs-client。两个结果 SHA-256 一致，41 个全局定义一致，保留 interconnect_summary、interconnect_graph、icc_set_bw，原对象作为反例被拒绝。不是完整内核链接或实机通过。
- WSL 临时位置为 /mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/icc43。未修改正式 ACK 基线、模块清单或镜像。此改动独立验证，不能混进首次 ABI 对照；正式接入须更新补丁系列与源树锁定，跑六层检查。开机后核实对应 WARN 消失、正常 ICC provider 和八核频率、UFS、显示及 USB 没有回退。
