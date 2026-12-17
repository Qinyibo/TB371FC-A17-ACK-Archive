# USB27 · 板级 AIDL Gadget 离线接入候选

2026-12-14，实机仍是 Boot20 + Vendor21，未重启或切换控制器。[实机读数](../usb26/observed.log)。本轮不增加 M3 的实机分数。

[完整板级差异](native-gadget.patch) 包含上一轮 usb-device.patch 的全部改动，不可重复叠加。针对 79e6a3990 加 M3 工作树，通过 git apply --check --directory=aosp17/device/lenovo/tb371fc -p1。没有改正式产品，不把独立编译的 ELF 当作交付预编译库。

- A17 的 system/core/usbd/usbd.cpp 在持久设置为 adb 时启动 adbd，向已声明的 AIDL 服务传空回调与 0 ms。三份 rc 的独立初审没有覆盖该源码，已按实际源码修正启动判断。保留上游 init.usb.rc 与 init.usb.configfs.rc。产品在 post-fs 配置静态实例与 FunctionFS，sys.usb.configfs=2 排除上游 0/1 两种写入触发。动态绑定、释放和重连只交给一个服务。
- V2 接口来自 AOSP 冻结的 aidl_api/android.hardware.usb.gadget/2，哈希 e477897d6c4005509cadabfab42cc46cc43dab84。候选以 Binder 轮询和 FunctionFS 通知驱动。读取 /config/usb_gadget/g1/functions/ffs.*/ready 和控制器绑定状态，运行时查询 current_speed。仅实现 NONE、ADB、MTP、PTP、RNDIS、NCM 及相应 ADB 组合；内核没交付 MIDI 或 accessory，不声明 host、accessory。产品 ID 参考 [Google gs101 实现](https://android.googlesource.com/device/google/gs101/+/fd8ae4af90419640564fd8dd73dfbc255bb881a0/usb/gadget/UsbGadget.cpp)。未照搬平台专有中断、延时或电气配置。
- [独立 API36 编译与符号审计](check.log) 通过。AArch64，4 个 LOAD 均对齐 16 KiB，直接依赖 5 个同机库，100 个动态导入无缺失。只比对符号和版本，未验证设备链接命名空间。
- [检查](checks.log) 覆盖 rc 语法、对照 Vendor25 与实际平台元数据增加 VINTF 片段、checkfc、neverallow、secilc。主机策略实验核对了新增的 [5 个 CIL 条目](udc.cil)，未重跑全图。独立 RRO 已验证目标资源可覆盖。[反例](negatives.log) 覆盖声明版本、FunctionFS 及重复 UDC 写入。
- 审查作业 72652c1a26c43012354ef198f72451c9、678ead673db26c4dd9dbd939290ab9a5 已结束。后续版本补入控制器与链接读回、重启后绑定核对、队列溢出重新读取、回调预算检查。带回调的超时请求应终止，不能在已经通知失败之后擅自重新绑定。

## 接入前仍需验证

正式 Soong 构建、完整 Vendor 标签与 VINTF 检查尚未执行。首次上机应保持已知可用的 USB2 内核，不与 SuperSpeed、DP 或内核 ABI 变更同轮。重点验证 usbd 到 ADB 的开机时序、configfs 目录和 FunctionFS ep0 的实际权限、Android UsbService 和 Gadget AIDL 注册、拔插与 adbd 重启恢复、功能切换、物理速度和应用层文件传输。未验证 USB VTS。不能仅凭离线检查在无人值守时替换唯一的调试通道。

WSL 独立目录 /mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/usb26.1aQxhUXx/usb27 。
