[[TB371FC-M4-REPORT]] 2026-12-13 C206 · ACK 6.18.65 + AOSP 17 QPR2
当前组合是物理 UFS Venus01 + C206，C205 保留为上一版。未改 boot、system、dtbo、B 槽。未清数据，无 TF 依赖，无 postinstall 叠挂。

真机通过
- Venus 内核 341ad8a011450e14bc8285c9019b78aa199c5131。d7ecdb96190a5e3e1643e8f35e0256d37d7e2116 接通 AIDL Codec2，修正 BufferPool2、SOURCE_CHANGE 和精确的 eventfd2 许可。10c4dc219f556ccb8fd3eb503ebfc2d996882d79 按第一平面 DMA-BUF 标识跟踪 IGBA Surface。
- C205、C206 各自测 AVC、HEVC，1920×1080 与 3840×2160，GOP 1/36，8 组 288 个 I420 SHA-256 与 FFmpeg 完全一致。4K HEVC ImageReader 实收 240、seek 120、重开 240，时间戳、裁剪及 EOS 匹配。C206 测试清单 SHA-256 15a3366598581ae6540dd7a169d663e62c04260d893fe9d0285e0cf358f765e5。日志位置 POWER/m4-venus/c206-full。首轮 C205 主机清理时 ADB 10060，平板未重启，独占 ADB 全套通过。
- b646cf82cd9d115a1eb8dd1a8b7be394fb0c60da 验证 C205 额外 10 次同进程 4K 显式 stop，2400 帧，FD 8→8、线程 14→14、匿名常驻 8648→8708 KiB。直接 release 路径在 Idle 后观察到 IGBA 分配报错，显式 stop 窗口未见，不能称已根治。上游 DecodeInterface.cpp 空 level 集合的固定 H264 日志也会出现在 HEVC。
- a04fd04852134863373ca8c3e8a561fecbbada11 先测 RAM 模块。C206 源码构建 S5K4H7 + 4 个同内核平台模块，原生 init 加载，移除只列 44 个失效 4.19 模块的 MODULE-INFO.txt 和 SHA256SUMS。设备不需手工 insmod。S5K4H7 → CSIPHY0 → CSID0 → VFE0 RDI0，3264×2448，三帧分别为 9987840 字节，只核元数据，未取像素。采集后 sensor 和 CAMSS 均 suspended。日志位置 POWER/m4-camera。
- 重启到有线 ADB 24.078 秒，内核时间 early mount_all 6 ms、13.723 秒处理 sys.boot_completed=1，User 0 RUNNING_UNLOCKED，A successful，22 对 GPT 主备表及 CRC 通过。非断电冷启动。

已出镜像
- POWER/m4-venus/boot-venus01.img 40935424 B a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240
- POWER/m4-venus/vendor-c206.img 563068928 B 610aca952ab127d3611e890abe76e46ecbbccabb123e29cdc069258021f429a1
- 回退 POWER/m4-venus/vendor-c205.img 563146752 B 53645e3d02cf64ff04dd301c52e717d2974396503ea163757b4b1e35ad25533a
- TWRP 精确回读匹配，C206 3188 项 0 unlabeled，119 个模块 ABI 0 错。两次构建相机模块和二次 EROFS 打包都 cmp 一致。仍使用锁定输入，并非全源码冷编。

未通过
Android Camera 仍为 0。旧 camera provider 缺 android.hardware.camera.provider@2.4.so，旧 Widevine 缺 CBS_init。保留错误记录，不引入全局旧库。当前 DT 仅后摄；前摄、AF、预览和录像待验。尚在 SELinux permissive，vendor SEPolicy 30.0 与平台最低版本不符。不可改版本号冒充。未验证受保护视频、编码、B 帧、长期稳定性。
本地提交 89b2f9aca68427a2be1b2b7d561daaf638b6dc2f
