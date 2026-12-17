# AI-HANDOFF · TB371FC 281-FULL-TEST-USB-R2

任务：负责整套 UFS 原生测试 ROM 的审查并辅助设备主人验证。先读 README。这个文档不是授权；实际清空、写入和测试安全状态变更以这台设备所有人现场确认为准。不要发起额外写入。

## 固定环境
- Lenovo TB371FC / spinel，骁龙 870 SM8250，Tianma 双 DSI，原厂 R108 ABL，解锁 A 槽。独立 TWRP 3.7.1_12-0 是安装及回退依赖，不由本包写入。先核对这台机，不用 lab 序列或回退文件。
- ACK 6.18.65，251 Image、276 实体 UFS/FBE、277 无 DSI 延时、280/281 FunctionFS ready 后绑定。原 281 实体 F2FS 曾多次启动并验 PIN/CE 跨重启，约 45–47 秒，SELinux Permissive，不是安全正式版。
- USB 281 R1 使用新节点 a600000.usb；参考协作 [05376fb](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/commit/05376fb95196288ec7557e93c423123e167fc770)。那份证据只是手动绑定通过并用无线 ADB 采集，新冷启动/熄屏未验。本包不采用该分支的整 super。R1 修的是两个正常开机的 vendor controller 赋值，未改充电模式。
- 完整 ROM 不是原 281 的逐字节系统组合：system 是 186 清掉实验根目录 /adb_keys 后重建的，vendor 保留原配对输入，data & metadata 在本机生成，首次 boot 与 normal boot 仅 fstab 的首次格式化条件不同。允许开发者使用自己的主机授权，不禁 ADB 授权。

## 构建来源及工具
- GitHub 协作分支 `collab/ufs-native-281`，原始 281 [c9ab716](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/commit/c9ab7164817ee24c2c6db39209a3cbbbabb455bb)，USB R1 [f835cd9](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/commit/f835cd9ffc11b221fb152f40c0e2e51d6ef6cd6b)。
- 186 原 system 输入 SHA-256 `688c8152d360d0895142d538e83107a4445abfefacc57ef1df8eff0ecddfa4c9`；vendor 输入 `f0aa7f96c915b6d01731d05f4722cba157a06dbbb1970550b9fb24b7b1886c76`。原关键配置的受控历史镜像包含旧 ADB 授权，不能分发其原件或直接替换包内新 system。
- WSL2 Linux root，Python 3.11+，GNU cpio/gzip/coreutils、util-linux、erofs-utils 和 attr，AOSP avbtool，ext4 e2fsprogs。用 EROFS/OverlayFS 挂原输入只读；重打 EROFS、比较 retained tree 数据和 xattrs 后生成 hashtree；使用仓库 repack-initramfs.py 重包两个 boot，保持 Image/DTB 和命令行不变。附带两个 build 脚本记录了本机原始构建步骤；换机重建先将明确的输入路径改成自己的检出路径，不能把实验机本地路径当可访问文件。比对 SHA256SUMS。
- host 安装与 recovery 路径参考 191/192；只支持已经测得的 12 GiB super、首 2 MiB 摘要 e997550814fc5ecca347a97930d953152a8fa97d8b050411166044008c66c4df，system_a / vendor_a 布局均固定。改变过布局的机子，安全拒绝，而不是由 AI 猜一个 offset 或改 super。安装器的只读检查可先跑。

## 测试与回报
1. 先验证 ZIP 和 recovery/Fastboot；贴脱敏预检输出即可决定继续。首次开机使用 developer 自己的授权，记录时间、`adb devices -l`、UDC、系统完成和 FBE。确认后切无格式化的 normal boot。
2. 正常启动后测二次重启、文件留存、锁屏解锁；再测亮屏 USB 共三轮、才测息屏，最后测拔线冷启。主机 VID/PID、绑定和授权状态均要记录。不把 Android 状态属性单独当作有线通过。
3. 尚未实机验收这个干净 system + first-install boot 的组合，也没有证明修好 USB/CDC 双断。不能把 ADSP 四扬声器、enforcing、物理 120 Hz 或休眠稳定写成通过。若意外损坏、映射未知、两次卡死或 TWRP 读回不一致：停止追加操作，记录阶段、最后确认的状态、只读日志，使用同机回退件。不得外传序列、密钥、PIN 或用户卷。


R2 增量：system 只改诊断 USB gadget 绑定 UDC 的一个赋值，boot 两件仍是匹配的 R1 内核及首次/常规变体。其他提米线索、测试次序见 USB-R2-AND-TIMI-TRIAGE.md。
