# TB371FC A17 P1V04 · 2026-12-15

本地提交 69d668bd466a5b99692d278b392e7ef5a99b3744。以 P1V03 为基底，只写 vendor_a，109252608 B。SHA-256 238596793df044bf259676b286a76ef19f468c55771e640e26c911ae59ba4faa，TWRP 与 Android 回读一致，A 槽成功、重试 6。115 个模块、6622 导入匹配，VINTF COMPATIBLE，0 unlabeled。保留原有 Permissive 和两处未提交策略文件。

在原生 v4l2_codec2 清晰 HEVC 路径上解析前缀 SEI 的母版显示色度、亮度、MaxCLL 和 MaxFALL。按完整格式自动选码从 null 变为 c2.v4l2.hevc.decoder。1000 和 600 尼特两组 4K30 测试信号及 SDR 对照，120 个像素哈希与元数据逐项匹配，另同一实例四段切换全部 120 帧符合预期。SDR 元数据字段全零，transfer 3。4K120 熄屏 7200 帧，原 288 像素哈希及 600 帧 Surface 回归通过。未验加密内容、HDR10+、三方流媒体、完整冷编和物理显示亮度。

内屏实测 4K30 无声循环，900 帧回调与解码 PTS 一致。初版测试程序以浮点估计最后 PTS，误差 1 微秒导致断言，已改为逐帧与实际解码 PTS 比较。SurfaceFlinger 收到 P010 BT2020_ITU_PQ，forceClientComposition=true，内屏 hdrOutputType=SDR，supportedHdrTypes=[]。Perfetto 报数据丢失，不能证明物理零丢帧。下一步只在获得足够证据后推进 HWC 和 DRM 的面板能力与色调映射，不硬开 HDR 或强改 10 bpc。

证据 D:/capture/TB371FC-20261215-P0/P1V04/ 下的 verified.json、switch04.log、post-surface.txt、hdr-display.log、hdr-display-output.txt。原厂面板记录在相邻 P1V03/zui-panel.txt 和 live-panel.txt。回退指令在上级 P1V04-ROLLBACK.txt。
