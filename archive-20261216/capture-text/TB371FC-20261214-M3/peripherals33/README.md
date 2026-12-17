# M3 · 读卡器、exFAT 与蓝牙 HID

实机 Boot20 + Vendor21。没有写实体卡、切换蓝牙、按键、挂载设备或改动分区。[现机只读结果](baseline.log) 只见 CPU 侧的 mmc 控制器，当前无对应驱动绑定，无 /dev/uhid。系统蓝牙已开启，但 HID host 没有注册。

## 蓝牙键鼠

内核候选 CONFIG_UHID=y、CONFIG_HID_GENERIC=y。A17 的 HidHostService.isEnabled 取 BluetoothProperties.isProfileHidHostEnabled，未配置时返回 false。当前蓝牙应用与源树构建产物 SHA-256 一致，HidHostService 与属性读取入口都在。BluetoothProperties.sysprop 声明 bool，系统 property_contexts 指定 bluetooth_config_prop。进程已具有 3011 组，即 AID_UHID。AOSP ueventd 与 SELinux 已提供 /dev/uhid 0660 uhid:uhid 及 uhid_device 访问。

[单项改动](hid.patch) 仅在板级产品里启用 HID Host。ckati 与 post_process_props 校验只增加 [一个布尔属性](hid-prop.log)。没有启用 HID Device，未改 A2DP 或音频服务。后续须在配套 M3 内核上检查节点、进程、HID 注册，再实际配对键盘和鼠标测试输入、断开重连和睡醒。

## 外置存储

[exFAT 真机内存文件试验](ram-exfat.log) 使用 /dev 下本次新建的 64 MiB 普通文件。格式化、仅检查模式、检查前后 SHA-256 和空白文件反例通过，所有临时文件已清理。此项只证明系统工具可用。现机 /proc/filesystems 无 exfat，当前 fstab 仅有 usbotg 规则。新内核编入 exFAT 和 UTF-8，旧 Vendor 未交付 sdhci-msm.ko。

[历史路径](devpaths.log) 来自同项目 test-070。用平板实际的 libfs_mgr.so、libc++ 和 Bionic fnmatch 在临时目录解析候选 fstab，旧七条保持一致，增加一条可移动卡规则。[实机解析](fstab.log) 覆盖两组整盘样例及分区、特殊设备、UFS、USB、虚拟盘六个排除样例。没有改变运行中的挂载，未连接真实卡复核当前版本的完整路径。

两种补丁按前置版本二选一，禁止重复应用。

- 直接基于 M3 源码时用 [microsd.patch](microsd.patch)。
- 已合入 Venus29 时用 [microsd-after-venus.patch](microsd-after-venus.patch)，保留 Venus 的 early-init 和卡槽单独的 init 顺序。本轮合并检查走此路径。

[模块记录](sdhci.tsv) 中 91 个符号导入全部匹配，两个独立构建的模块一致。增加 6 个 MMC 选项约束及交付检查。[负向验证](old-queue.log) 拒绝漏交付的模块清单。

A17 vold 的 Exfat.cpp 会调用 fsck.exfat -y，可能自动修复卡上的结构。现场只用允许写入的测试卡。确认物理介质出现、vold 挂载、实际 rw 标志、中文文件名读写与哈希、弹出重插。不要把 fsck 成功或节点存在等同于读写通过。读卡器仅用于外置存储，启动仍直接走机内 UFS。
