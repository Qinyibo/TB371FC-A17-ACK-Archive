# TB371FC 原生 USB 修复离线复盘

## 181 现场实际运行的不是 6.18

181 刷入的是该机原 TWRP recovery 备份（SHA-256 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7），之后进入 userspace fastboot。拆包内核字符串是 Linux 4.19.157-perf+（2024-08-19）；内核包含 CONFIG_USB_DWC3_MSM、CONFIG_USB_DWC3_DUAL_ROLE、CONFIG_USB_CONFIGFS_F_FS。不能用这次断联证明 6.18 DWC3 或 ACK 挂载路径出错。

主机日志中，进入 fastbootd 后的恢复设备 bcdDevice=0x0419、18d1:d00d、bulk max packet 512，属于 USB2 High-Speed 路径。libusb 清单记录 62 次恢复设备出现、63 次空清单（含预期的模式切换边界，不等于 63 次物理拔插），没有 SampleFailed。fastboot getvar 真正多次报 Windows USB read 31；普通 bootloader 的 52 次串行只读对照均通过。181 的采集器每约 0.4 秒主动读取 USB 描述符和字符串，未 claim、未 reset，不是纯被动观察。没有同一时轴的板端 init/fastbootd/UDC 事件或可独立证实总线掉线的主机 hub 事件。

## 第一修补候选：原 TWRP 的 ConfigFS 配置只能有一个所有者

原 ramdisk 内有两条完全相同的复合属性触发：sys.usb.ffs.ready=1 && sys.usb.config=fastboot && sys.usb.configfs=1。
- system/etc/init/hw/init.rc:208：设置 PID 0x4EE0，链接 ffs.fastboot 到 configs/b.1/f1，写 g1/UDC，设置 sys.usb.state。
- init.recovery.usb.rc:133：先删除 f1，设置 PID 0xD00D，重新链接同一 ffs.fastboot，写同一 g1/UDC，再设置 sys.usb.state。
- none 路径也有重叠，通用与板级规则均涉及解绑及清理。板级文件另外含有初始化阶段的 MSM DWC3 idle/peripheral 切换；应采样命中时间，不把正常的初始化角色切换误判为故障。

这是确定存在的配置所有权冲突，未证实就是持续掉线根因：解析时实际加载顺序、属性触发次数、绑定调用返回、fastbootd 是否重启都无板端证据。第一对照保留原 TWRP 不变，停止 libusb 描述符采集，只留一个 fastboot 进程串行只读查询，Windows 用 PnP/hub 事件，被动记录；如能取板端日志同时记 sys.usb.config/state/ffs.ready、init fastbootd 的 PID/退出、UDC bind/unbind、DWC3 reset/disconnect 和 boot ID。

若仍复现，做单变量 recovery ramdisk A/B：只去掉通用 init.rc 对 configfs fastboot 就绪的重复绑定分支，保留设备专用处理器、原有 0xD00D、同一内核/DTB/线口，并保留 start fastbootd 和正常退出/解绑。首轮不同时改 PID、不改 PHY、不改驱动、不强制禁用省电。只有证据表明重触发仍来自 none 所有权才继续收敛退出过程。若事件显示 fastbootd 进程先退出，修 daemon/FunctionFS 生命周期；若 UDC/控制器先 reset 而进程正常，进入设备端 DWC3/USB2 PHY/角色/供电诊断；若板端始终 configured 而 Windows 侧丢设备，优先查 host driver/port binding，并把 PID 对照作为单独变量。

## ACK 分线，不移植这个 TWRP 补丁

062 已证实 vanilla 6.18.64 在 UDC=none 上 EBUSY；063 回移 ACK 语义后枚举 0106 并取得认证 ADB。这是与 181 4.19 TWRP 不同的一次原生修复。仅在当前 ACK 复现时，按 gadget 单所有者、FunctionFS ready 后绑定、通过接口描述符与认证 ADB验收；不能只看 PID。协作者的 NCM 传输停滞（Android 启动前）和进入 Android 后两个 NBD socket 同时断开是两种现场；隔离网络命名空间能保障后者，不证明 NCM 停滞和 TWRP 均被修复。PS5169 的 USB3/DP、正反插在较晚的独立测试处理，不作为当前 USB2 断联的首改项。

## 验收

在供电通过既有门槛后开展。优先测试只读：三次独立进入 fastbootd，每轮 60 秒空闲、连续串行只读查询、一次返回同机 bootloader；允许进入/退出时预期的一次枚举，不允许会话中断、控制器异常或手工重插。连续稳定后才能谈真实单分区回退测试，另做安全审批和顺序；不整写 super，不用分块重试掩盖失败。本次仅离线读取和记录，没有操作平板或修改内核。

## 离线复核 2：导入关系确立，运行顺序未证实

/init 指向 /system/bin/init；system/etc/init/hw/init.rc 第 4 行明确导入 /init.recovery.usb.rc，ramdisk 没有 /init.rc，原 boot header 未发现 init_rc override。两套触发不是两个互斥文件。无法从现有日志确定哪条 USB 写操作先执行或失败，也无法确定 fastbootd 是否先退出。

181 在约 62.08 秒内记录的 62 条有效 TWRP 枚举全是 18d1:d00d/0x0419，没有捕获 4EE0。61 次空清单后恢复可见，中位 0.412 秒，接近旧采样间隔。不能将空清单当物理拔插计数，也不能认定 PID 反复切换；fastboot 的 USB read 31 仍是独立失败证据。

已在内存中确认只删除通用 init.rc 208–213 行，可保留唯一板级 D00D 绑定、fastbootd 启停、ADB/sideload 及旧式分支。原通用 init.rc SHA-256 d4ce8a5673e1c3030568a8a224028b127cf8693fd1df3184aac85baf53bed3e0；板级 USB rc a5cd307295e93ce48237ee73275431fa08fb71a9e3ebef448ca0160a91281eca。草稿未应用或打包。先用原件关闭主动描述符扫描再做只读对照；若仍复现，才用该单变量草稿做 A/B，并采集 fastbootd PID/FunctionFS、UDC 和 Windows PnP 事件。
