# TB371FC · A17 实机内存核账

当前 Boot20 + Vendor21 的 MemTotal 为 7,637,860 KiB。与协作者 LOS v2、v3 的 7,701,464 KiB 相差 63,604 KiB。已解释本机从 test-281 到当前基线的 8,680 KiB 变化，另有 54,924 KiB 在 test-281 就已存在。本次没有更改任何保留区。

## 现机核对

[本轮实测](accounting.log) · [开机摘录](boot.log) · [12 组异常样本](negative.log) · [历史分段](steps.tsv) · [查找范围](index.log)

- 8 GiB 扣除 70,656 KiB 不在内存银行内的地址范围后为 8,317,952 KiB。再扣 20 段 no-map 共 378,480 KiB，得到顶层 System RAM 7,939,472 KiB。
- 内嵌声明共 347,212 KiB，其中 32,768 KiB 可复用 CMA，启动后已释放 9,952 KiB initrd 和 2,880 KiB init。扣除净占用 301,612 KiB，得到 7,637,860 KiB。
- 两区 managed 合计 (402,100 + 1,507,365) × 4 KiB 与 MemTotal 相同。启动时 8,317,952 − 692,924 + 9,952 + 2,880 也一致。Memory 日志首项为当时空闲页，不能用作 MemTotal。
- 主机工具提交 9ee2baa11c3499b9cb1174043e1a9dc61a7790b1。复测输入为 D:/capture/TB371FC-20261212-POWER-01/unified-1213/board-1213/boot-source/native-ssc-11/memory23-57dfca7f-236c-40be-b12c-a6f62e87762f 下的 live.dtb、iomem、meminfo、zones，以及本目录 boot.log。设备树 SHA-256 为 1cea6b8b458abf3e6217e19987eb3fed6fc469136af31cd4f7baa0c3555ff703。异常样本只修改副本。

## 差额边界

本机 test-281 的 live DTB 与现机银行总量、20 段 no-map 和 1 MiB ramoops 一致。按启动预留减已释放 initrd 比较，分段变化为 308、8,240、128、4 KiB。最大变化出现在引入 BTF 的构建段，rodata 同期增大 8,268 KiB。此段还含编译设置变化，无法把每个字节都归给 BTF。中间各行 derived-MemTotal 为推算值。

协作者 401970773 引用的源码树 26fcec53b66ea85a00aaf7f2bf4ace516fe69cb6 可见 19 个共用 no-map 段，含 80 MiB 高区保护，未见本机的 35 MiB splash。见[对比](dts-compare.log)。其实际打包从资源目录读取 board.dtb，公开 DTS 不能证明运行时布局。本机 ABL 也会重写内存银行。当前实测 SWIOTLB 为 64 MiB，双方相关源码及配置没有显示 LOS 一定省了这 64 MiB。

还需同版 LOS 同一次启动的 MemTotal、CmaTotal、zoneinfo 分区汇总、Memory、软件 IO TLB、保留区和 init 释放日志来分解剩余 54,924 KiB。保留启动画面、ramoops、高区保护、CMA、SWIOTLB 和八核统计所需 BTF。
