# M1 AIDL Boot Control · 2026-12-13 00:20 现场结论

**未通过，停止写入。** 设备 TB371FC-UNIT-A / spinel 在 bootloader Fastboot，A 槽可启动，retry=5，successful=no，3744 mV。最后 Android 实测 24%、3683 mV，低于常规写入门槛。后续启动前先复核电量与槽位。未触碰 /data、/metadata 或 B 槽，未手工标记成功。

## 已执行

- 用户授权一次 set_active a。Fastboot 返回 OKAY（0.018 秒），从 1 恢复到 7。TWRP 3.7.1 核对 A 槽、boot_a=sde11、boot_b=sde34。原始 boot 和不变 vendor 的精确读回在 twrp-base.log。
- 复现原始 guard 得 98dc78807cac363871e1af4ce15aac4032042e0ac5cf0c4a493c85d152780a44。A17 专用差异在 0001-a17-qti-gpt-parent.patch，入口在原 ramdisk init:157 的 prepare-persistent，板级 storage 校验与准备耦合。增加两槽名称、编号、大小核对。只把 sde 父设备排除在设置只读的范围外，不解锁子分区。检测到 97 个节点 93 个只读，sdb=1、sde=0、sde11=1、sde34=1，见 a17-gpt01/first.txt。
- 仅一次写 boot_a，文件 boot-a17-qti-gpt.img，61390848 字节，5cffe686024cfad3eb21893c1bb2b3dbbe27b23167aa914102b332a70503ce77，Fastboot 发送与写入返回 OKAY，合计 1.809 秒，未进行刷后分区哈希回读。gpt-pack2.log 验证 271 个条目仅 guard 内容不同。保留原 vendor_a 735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c，3212 项 0 unlabeled。源码重编 AIDL 二进制与机内相同，见 replay.log。
- 首次启动主机 112.016 秒枚举 ADB。a17-gpt01/boot.log:423–424 仍报 -1。a17-gpt01/kernel.log:31273 是 system_server 发起 reboot,Checkpoint commit failed。利用系统自动重启抓调用并立即退回 Fastboot。没有为重现再刷包。

## 原始证据

a17-gpt-auto/hal.txt 末尾与同进程 syscalls 第 23–26 行：

    gpt-utils: gpt_set_header: Failed to write back GPT header
    gpt-utils: gpt_disk_commit: Failed to update primary GPT header
    bootcontrolhal: update_slot_attribute: Failed to write back entry for xbl_a
    BootControlTB371FC: markBootSuccessful failed: -1
    openat(AT_FDCWD, "/dev/block/sdb", O_RDWR|O_DSYNC) = 6
    ioctl(6, BLKSSZGET, [4096]) = 0
    lseek(6, 4096, SEEK_SET) = 4096
    write(6, ""..., 4096) = -1 EPERM (Operation not permitted)

首个实际失败操作是高通后端提交 sdb 主 GPT 头，尚未到 sde。xbl_a 是本次更新属性的分区名，以上操作没有写入 XBL 程序内容。当前无法证明放行 sdb 就足够，也未证明需要 sdc/sdd/sdf。禁止逐盘试放。当前 guard 仍有只读限制，其他内核写保护有无叠加也需核实。

## 二选一

A. 推荐先只读核验 QTI 分区映射和成功标记逻辑，列清实际涉及的父 LUN、主副 GPT 与受影响槽位，再裁定最小允许范围。保留子分区只读，特别核对父盘可写对整个 LUN 的影响，禁止手工写 GPT、绕过校验或盲开全部盘。再次实机前必须有同机回退和电量门禁。
B. 保持 Fastboot，不再写盘，离线审计原厂后端及其安全边界。旧 boot 与本轮 AIDL 组合已实测同样会循环，单独回退旧 boot 不能恢复桌面。完整回退需要独立裁定和分区逐次校验。

当前工作树 git diff --stat 为空，失败差异独立留在本目录，未 commit、未 push，80 秒挂载问题没有合入。前一报告 M1-GPT-UFS-20261213.md 的 retry=1 已过时，本文件优先。
