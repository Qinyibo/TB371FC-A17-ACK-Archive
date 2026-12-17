# 09 · HEVC Main10 已解码，但物理内屏仍为 SDR

请作为独立工程师交叉核查，仅使用本文件中的现场材料与可查证的公开上游资料。机型是联想小新 Pad Pro 12.7 2023，TB371FC / spinel，骁龙 870（SM8250-AC），AOSP 17 QPR2，ACK 6.18.65，机内 UFS 直启。截至 2026-12-15，在机组合 WR01 boot + UG01 vendor。WR01 相对 SS03 的启动包只变更 ath11k.ko。文中早期测量只代表各自版本。文件可独立阅读，你没有本机、固件或私有仓库访问权。

目标是原生、稳定、可复现、方便社区移植。只做分析，禁止操作设备、改分区或索取凭据。不要引入常驻看门脚本、固定延时、隐性回退、吞错、全局替换库、虚假能力声明、降低安全或热保护。不要建议重新开发已验通的部分。

## 请画清端到端能力边界

天马 NT36532 双 DSI，主线 MSM DRM/KMS + drm_hwcomposer + minigbm + Mesa。机主在原厂 ZUI 上使用过 HDR，但尚无足够证据证明当前物理链路支持真 10 bpc。只分析内置屏色彩链路，不重做已通过的解码功能，不讨论 Type-C 外屏或跑分卡顿。

## 证据

- P1V03 同机 3840×2160 HEVC Main10、BT.2020/PQ。ByteBuffer 与 ImageReader 各 30/30 帧和 FFmpeg 的 P010 基准哈希一致。Surface dataSpace 为 0x11c60000，color-standard=6，color-transfer=6。
- P1V04 原生 v4l2_codec2 在非加密 HEVC 路径解析前缀 SEI，传 master display、MaxCLL、MaxFALL。按完整格式选择 c2.v4l2.hevc.decoder 成功。1000、600 尼特信号与 SDR 切换有独立元数据检查。内屏 4K30 无声循环 900 帧回调与输出 PTS 一致。1000/600 是测试信号标记，不是屏幕实测亮度。
- SurfaceFlinger 存在 P010 图层，真实显示模式 hdrOutputType=SDR，已有记录 supportedHdrTypes=[]。以下摘录为旧实测，单帧 forceClientComposition 不能断定全部走 GPU。

```text
    activeMode={id=0, hwcId=2, resolution=2944x1840, vsyncRate=144.00 Hz, dpi=272.91x272.91, group=1, vrrConfig=N/A, hdrOutputType=SDR}
      forceClientComposition=true clearClientTarget=false displayFrame=[955 0 1990 1840] sourceCrop=[0.000000 0.000000 3840.000000 2160.000000] bufferTransform=ROT_2
+ name:[BBQ] TB371FC-VenusScreen#116#0(BLAST Consumer)0, id:774, size:24503.11KiB, w/h:3840x2176, usage: 0x400900, req fmt:54, fourcc/mod:808530000/0, dataspace: 0x11c60000, compressed:
META 0 0 6  34000 16000 13250 34500 7500 3000 15635 16450 1000 50 1000 400
META 0 1 6  34000 16000 13250 34500 7500 3000 15635 16450 1000 50 1000 400
```

## 请重点判断

1. 逐层区分 10 位内容、缓冲格式、合成目标精度、色调映射、扫描输出位深、DSI 线格式、面板原生位深及抖动。哪个最早可观测分界能证明降为 SDR 的位置？
2. AOSP SurfaceFlinger、RenderEngine、Composer3、drm_hwcomposer、DPU、DSI 与 panel 各要查什么？内屏没有 HDMI EDID 时，应如何核实实际能力？哪些需要同机 ZUI 日志、面板资料或校准仪器？
3. 如何用相同片段比较 HDR 与标准 SDR 色调映射，防止把截图、10bit 解码、元数据非空或强制属性当物理 HDR？若只支持可靠的 SDR 输出，请给正确保留色彩与亮度的方案。禁止伪报 HDR、强改位深、盲调面板寄存器或超出亮度/功耗保护。

## 请按这个格式交付

开头给一句裁定。接着只列两个最有区分力的假设、各自的关键反证。选下一轮唯一首选实验，写清不变量、要采的字段、时钟、通过和失败条件、如何还原。给最小原生改动位置及不应修改的层。资料请链接到明确版本的上游代码或提交，前提不符时说明。缺证直接标明，区分推测、代码事实与实机事实。控制在一页以内，避免泛泛排查清单。
