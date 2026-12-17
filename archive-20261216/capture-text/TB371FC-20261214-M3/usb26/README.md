# TB371FC · M3 USB 设备模式与构建自检

主机日期 2026-12-14。设备时区显示 SST，实机按 boot_id 关联。只读现机，无刷写、重启、端口角色切换、声音和屏幕操作。基线 79e6a3990 加工作树 M3 变更。以下均为独立离线实验，不在正式 release 清单，不能直接刷入 Boot20 + Vendor21。

## 实机差距

[现场](observed.log) 中 UDC 已 configured，sys.usb.state=adb，AIDL IUsb 存在，同时系统服务 usb 和 IUsbGadget 缺席。三项 USB feature 均为 false。A17 的 SystemServer.java 2574–2584 行只在 host、accessory、打开特性开关且声明 device 或模拟器时启动 UsbService。该平板已打开 enable_feature_usb_device，真实支持从机模式。UsbService.java 265–272 行还决定是否创建 UsbDeviceManager 和 UsbPortManager。不能用虚报 host、accessory 或新建伪 android_usb 节点解决。

[板级差异](usb-device.patch) 是暂存的 4 文件 9 行修改。只声明 android.hardware.usb.device，启用原生 config_enableUdcSysfsUsbStateUpdate，给 a600000.usb 的 state 文件标记 sysfs_udc，复用 AOSP system_server.te 的现成只读权限。UsbDeviceManager.java 650–669 与 JNI 282 行使用 sys.usb.controller 与 /sys/class/udc/.../state。实机 genfs 版本 202704 超过阈值 202404，两项开关都打开，现机 RRO 为 false，原 state 标签为通用 sysfs。

git apply --check -p1 --directory=aosp17/device/lenovo/tb371fc 通过。[实际系统 idmap](trial.dump) 包括新布尔值、导航栏、144 峰值与功耗模型。checkpolicy 基于本次 A17 Vendor 配置重编，CIL 对照只多 [一条精确标签](udc.cil)，加到 Vendor25 与实机对应平台策略后 secilc 合并通过，未传 -N。尚未进入正式产品构建。仅有这份差异时框架仍会选择 UsbHandlerLegacy，不能算已实现全 AIDL。硬件接口目录的 gadget service.example 有空实现及异板硬编码，不能直接移植。应先把真实 IUsbGadget 接好并确认 configfs 只有一个绑定者，再合入框架声明和 RRO 进行冷启验收。

## 内核与驱动

UTMI 选项用于没有高速 PHY 时替代 PIPE 时钟，见 ACK drivers/usb/dwc3/dwc3-qcom-legacy.c 787–794 与 dwc3-qcom.c 680–684。现机 max_speed 允许 super-speed-plus，但 UDC maximum_speed 和 current_speed 都为 high-speed。驱动 composite.c 1815–1827 依协商结果填写 bcdUSB，手改 rc 版本号不能提速。

[同机 DTBO 只读解析](../evidence/dtbo-26.log) 覆盖 14 个条目。索引 7 含 hq_redriver@28，compatible 为 hq_redriver,ps5169，节点不含 vcc-supply。当前 ps5169.c 通过 devm_regulator_get(dev, "vcc") 申请供电，reset GPIO 可选。尚缺真实电源轨映射依据，未编造供电或绕过 regulator 错误。第 7 个索引的存在也不能证明本次系统实际套用这段 overlay。DTSI 仅在主机编译，未写 dtbo 分区。板载 PS5169 驱动支持 C/E 的仅 DP 模式及 D 的 DP + USB，不能凭 4 lane DTS 断定一定并发。

## 构建结果

Ubuntu-24.04 路径根为 /mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/usb26.1aQxhUXx 。[完整哈希](images.sha256)。正式 M3 组合的准入顺序不变，不能先单刷这里的 boot。

| 镜像 | 字节 | 结果 |
|---|---:|---|
| native-control/boot.img | 31592448 | 控制组。与原 M3 首阶段对照 189 项，文件内容、属主、设备号均相同。18 个普通固件文件由 0777 收紧为 0644。 |
| ss/only/boot.img | 31629312 | 仅启用 SS 从机，保持 DP 关闭及 sink/device，保留原 PDO。3 个新模块，103 个首阶段 + 14 个 Vendor，6642 项导入。两个独立输出逐字节一致。 |
| test-ss/boot.img | 31637504 | 加 DP 节点和 typec_displayport。104 个首阶段 + 14 个 Vendor，6680 项导入。两个独立输出逐字节一致。 |

新方式使用内核自带 gen_init_cpio、AOSP 编译的 init、55 份逐项校验固件、板级 fstab、同源模块及 mkbootimg v2。首阶段未再复制旧 CPIO 和模块清单。[负向测试](tests.log) 拦截缺 init、错 DTB、错加载表和缺固件。两个变体分别对 Vendor25 执行 [SS 组合核验](ss/gates26.log) 及 [DP 组合核验](dp/gates26.log)，模块顺序、标签、checkvintf 通过。独立重编模块的 SHA、加载顺序、规则、回归和包内差异分别保存在 ss 与 dp。A17 产品仓没有加入新脚本。当前板级基底仍依赖已锁定的历史 DTB、启动头参数和提取固件，DTC 反编译回编仍有原有警告，不能视作完整洁净树复现。

临时目录中的 board/assemble.py 是离线构建实验，BSP 清单与门禁输出为独立输入。任何后续接入必须取代现有旧模板读取方式，不保留双轨。现机无 USB3、OTG、DP 或系统 USB 服务的通过证据，USB 控制器 AIDL 只支持 UFP。暂不改变用户设备的 USB 绑定。
