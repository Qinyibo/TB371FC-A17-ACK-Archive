# TB371FC · M3 合并检查与模块加载 · 2026-12-14

**离线集成验证，未刷机。** 平板仍运行 Boot20 和 Vendor21，SELinux permissive，原系统保持不变。此组用于核查彼此兼容性，包含多个功能改动，不能当作一次性上机包。检查所用 ACK 没有引入独立实验中的 USB3 和 DP 设备树。没有生成或写入新 system 镜像。

## 源码复核

- 基线 79e6a39902497dff39479f7b3602985d7da01c97。[9 项有序清单](series.json) 包含 SHA-256、对应相对目录和补丁路径。请以此清单为准，补丁在 TB371FC-20261214-M3 下按路径组织。每项在相对目录中以 git apply -p1 检查、应用。使用干净副本，不向当前未提交目录再次应用。
- [逐文件重放](replay.log) 对应 55 个受影响路径，包括删除 compare-c208.py。base-files.zip 只有这些路径的原始文本，不能替代完整代码仓。重放时 Git 对内嵌驱动补丁的上下文行提示 44 处空白警告，已保留原格式。该驱动补丁已通过 --fuzz=0、内核 checkpatch 与同源编译。
- 解决了 Venus 与读卡器的启动文件、模块清单和说明冲突。读卡器使用 [衔接版](../peripherals33/microsd-after-venus.patch)。Power 使用 [正式构建参数版](../integration34/04-power-product.patch)，独立编译与完整产品的差别来自两个调试头文件路径和链接顺序，按正式路径及顺序重编后的对象和可执行文件完全一致。变更包含 HID 主机、Wi-Fi 的双开关、USB Gadget、板级功耗表和 ADPF、触控、Venus 和模块域。
- 集成目录为 Ubuntu-24.04 的 /mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/peripherals33 。source-preview 为第 8 项结果，module35/candidate 为第 9 项结果。graph34 用主机私有挂载隔离旧输出和新构建，镜像内没有引入运行时叠挂。根文件系统空间不足，新增编译输出在 /mnt/aosp17 的 ext4 上。避免在根文件系统启动大型构建。
- 首次生成图时漏接 HexagonRPC 和 Mesa 输入，补齐后严格验签清单。Soong/Kati 写出图后，soong_ui 在隔离输出的空统计目录重命名处退出。修正主机私有挂载的目录重命名选项后直接使用该图运行目标，未声称原 soong_ui 调用成功。预检 365 步，[实际 332 步](../integration34/stage.log.status) 276.463 秒，之后两次 RC/策略增量为 [40 步](stage35.status) 与 [34 步](final35.status)。这些用时不含生成图，不能据此保证后续耗时。
- [整体验证记录](recheck.log) 和 [最终标签与策略对比](final35-post.log)。boot 98 + vendor 17 个模块，6,611 个导入项，全部 115 件与各自锁定的字节哈希相同。[规则](../integration34/check.tsv) 共 297 条，其中 230 保留、19 新增、48 复核，阻断为零。[新镜像](final35-pack.log) 650 个条目、0 unlabeled、实际平台元数据 checkvintf COMPATIBLE。168 个应用处理器 ELF 中 151 个为 16 KiB 对齐，17 个保留既有获准的传感器例外。音频和 Gatekeeper APEX 另查 65 和 15 个 ELF。Wi-Fi 系统默认键只构建了单文件，现机并未启用软件 PNO。
- [精确镜像位置、大小和哈希](images.log)。Boot v2 为 30,269,440 字节，Vendor raw 为 106,164,224 字节。[重复打包](repack35.log) 原始和稀疏 Vendor 分别相同。未执行完整三仓从零冷编或 OTA 验证。

## 模块加载专项

[当前系统证据](current.log) 显示 vendor_init 直接加载模块被拒，内核 worker 读功放固件也被拒。原来的 0 unlabeled 无法检测标签是否精确。第 9 项 [修订](native-loader.patch) 在同一批次中将 15 个 insmod 转为 6 条按原阶段执行的 AOSP vendor_modprobe 命令，带参数调用单列，保留 enable=0 和两组音频参数。未添加服务脚本。17 个 .ko 标为 vendor_kernel_modules，授权只限于原本的专用模块加载域、内核及已锁定的 QS 固件类型，未给 vendor_init 授予 sys_module 或 module_load。

使用系统实际 /vendor/bin/modprobe 的 -D 查询模式和新镜像的模块索引，[15 个目标可解析](dry.log)，前后模块清单一致，临时目录已清理。没有实际改变功放状态。Debian 主机系统库不能解析 Android 策略，使用 AOSP 同源构建的 libsepol.a 核验了 [原策略](before.log) 和 [最终策略](trimmed-policy.log) 各 20 项访问决定，去掉了基线已经具有的重复规则。策略合并通过，未证明整机 enforcing 通过。独立复核作业 5606ee6df1ffac4bcee47f51c5cffaa0 已结束。

现场仍要核实模块实际加载域、依赖顺序、PAS/SLPI、声卡、Wi-Fi、蓝牙、读卡器状态、启动时间与重启一致性。microSD 只用允许写入的测试卡。正式部署严格按功能拆分，不以合并验证包替代逐步准入。
