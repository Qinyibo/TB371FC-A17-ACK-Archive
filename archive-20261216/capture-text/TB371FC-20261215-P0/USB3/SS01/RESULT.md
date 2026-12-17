# SS01 · 高速数据链路试验记录

当前为本地 f46c355cb5f1ceeb2b95eb930ced93324f496a33 的 SD02 Vendor 加 SS01 测试 boot。SS01 未合入正式基线。镜像在本目录上两级，回退 boot-touch02.img。

- boot-ss01.img 为 31649792 字节，SHA-256 `325b6f274f06d531d0bdfcef7f555e05b289aaf19287ddc4c323680d5500891f`，两次打包、启动后回读一致。USB 设备角色保留。无 DP 宣告。DTS 和加载顺序在 source/，构建现场为 WSL /mnt/aosp17/tb371fc-p0-clock-1215/usb3，依赖 Touch02 原封装与 SD02 模块。未做全包从零复现。
- SD02 使用 vendor-sd02.img，109277184 字节，SHA-256 `a2c424947ac82e3c8ab81aa6a038485f57f33f608aaf2ddd730cf2097c8b3020`。未写 system 或修改卡上分区表。Android 自动挂载 FAT 便携分区。
- PS5169 与 QMP combo PHY 绑定，Type-C supplier 可见，119 个模块在机 ID 匹配，6832 个导入无冲突，实机 VINTF COMPATIBLE。A 槽成功。PS5169 缺 vcc-supply，内核使用 dummy regulator，未证实真实供电连接。原厂 DTBO 第 7 项 fragment@76 只有 extcon 和地址等描述。未指定 EQ，未移植下游寄存器常数。
- Windows 识别 VID 18d1 PID 4ee7，端口 1 的 SupportedUsbProtocols=3，CompanionPortNumber=0，EX_V2 flags=10。平板上限 super-speed-plus，实际 high-speed。不要拿此结果判断线材性能。换主板 USB 3.x 口后先读当前速率，再做双向大文件哈希和正反插。只有实际 SuperSpeed 且电源语义核对完成后再考虑纳入正式构建。
- 没有以驱动加载替代 SuperSpeed、DP、充电或休眠回归验收。
