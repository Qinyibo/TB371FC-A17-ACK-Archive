# M4 后摄 · C208 S5K4H7 从 RAW10 到 Android 硬件缓冲区

设备 TB371FC-UNIT-A，A 槽，boot_id e6685a1e-6bb1-4990-ba84-d12f71deb861。POWER 为 D:/capture/TB371FC-20261212-POWER-01，本目录均为其下 m4-camera。Venus01 boot 与 C208 vendor 未重刷，镜像校验与回退见 ../m6-config/C208-HANDOFF.md。

- 09ebb72d5 在 camera/rear/ 基于真实媒体拓扑枚举 CAMSS，S5K4H7 → CSIPHY0 → CSID0 → VFE RDI0。GRBG10P 3264×2448，每行 4080 B，按 Android 实际各平面步长生成 816×612 YUV420。主机 ASan/UBSan 覆盖交错 UV、VU、分平面和 RAW10 低位。rear-ahb-01.log 与 rear-ahb-02.log 实测 3×30 帧逐像素校验，FD 8→8。吞吐含完整复检，不能当预览帧率。
- 70d7f4f90 增加曝光行数、增益和垂直消隐实测。rear-ahb-meter02.log 的帧间隔与原来报告的 292.8 MHz 不符。HTS 3580，VTS 2530 与 3036，反推阵列时钟约 272 MHz。原始均值约 64，场景近黑，不能证明色彩、明暗、方向或自动曝光正确。
- 26be4d319 修正像素率，不改 CSI 或寄存器表。两次同源构建 5 个模块字节一致，仅 s5k4h7.ko 改动。C208 盘上原件 a1eb927248eb6f558fa9c835b5687412000fb0cf79a67bddd60581cdba3df91e，本轮仅内存运行 s5k4h7-vt272.ko d6ef6d5f7fabb6fffe2162f423857348ba35d71f02892620f3fadf82beb5da92，模块 build-id note 的 SHA-256 为 e40bec5166854a1d8efca54982c9c8082f4cd6b423db3fdfe2a8e8ae8e1f8577。重启会恢复旧件。vt272-meter03.log 212 帧 30.031 → 25.041 → 30.028 fps，REAR_CONTROL_TIMING_PASS。vt272-02.log 90 帧 REAR_AHB_YUV420_PASS。未保存图像。
- 禁止再热卸载。旧 sensor detach 时 CAMSS 已卸载，5558.305395 秒触发 cam_cc_mclk0_clk status stuck at 'off'，见 vt272-kernel.log。随后节点已出现，以上硬件测试完成，两设备均回到 suspended。后续按 vendor 正常冷启动验证。
- Android 仍为 0 台，旧 2.4 HIDL provider 缺库反复退出，../m6-config/c208-rear-vt272.log 为同一启动第 5880 秒采样，system_server 918，电量 44%。Camera2、3A、镜头和前摄均未通过。下一步验证 A17 AIDL V4 的库依赖并对接真实 HWL。
本地提交 26be4d31923a9f937fa6c8f44af96b14e82b0707
