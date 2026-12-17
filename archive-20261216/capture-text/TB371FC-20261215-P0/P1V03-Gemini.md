# TB371FC A17 P1V03 · 2026-12-15

运行版本 dcc8175f35d5646e8e5f4801c881be3544227ac7。校验工具 72325dbd1f8a1328c1d2926a16854607526310d1。仅写 vendor_a，109248512 B，SHA-256 118a303af56d28fd6b16150308a6bbc5d4aa4be3ee32f22be0a05909e9a927d7。TWRP 与系统回读一致，A 槽成功、重试 6，115 个模块、6622 个导入符合预期，0 unlabeled，VINTF COMPATIBLE。SELinux 保持原状态。

删除逐像素 VU 拷贝和两张临时色度平面。三轮 20 种输入的颜色转换字节一致。4K 紧密 NV21 转换中位 2.218 → 0.945 ms，ABGR 4.304 → 3.864 ms。新增 29 个导出均来自原有静态 libyuv。无新增动态依赖。AVC Surface 编码的 1080p 和 4K 测试码流、150 个解码帧哈希均完全一致，未测到端到端编码速度改善。旧有 os_same_file_description 警告仍在。8 组 288 帧解码、600 帧跳转、10 次停止共 2400 帧通过。新校验每组 4K HEVC GOP36 从 15.434 秒降到约 3.2 秒。1918×1078 带 B 帧的双向跳转测试通过。仅解码跳过预滚帧的对照更慢，未并入。

## HDR 下一步

本机 ZUI 15 dtbo_a.img 8a536a063f21ad4fa46073bb95660aee0a84359703947ac99a00c671d0986438 和当前设备只读回采 dtbo_a.img c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372 都有天马 NT36532 节点的 hdr-enabled、色度、峰值与黑位。对应 bpp 24、DSC 8 bpc。不能由此推定原厂物理链路为 10 bpc 或承诺同样的显示效果。

实测 3840×2160 HEVC Main10 BT.2020 PQ 样片，按 MIME 选 Venus。ByteBuffer 和 ImageReader 各 30/30 帧与 FFmpeg 的 P010 原始帧 SHA-256 一致。Surface dataSpace 0x11c60000，输出 color-standard 6、color-transfer 6、color-range 2。完整格式含 HEVCProfileMain10HDR10 4096，findDecoderForFormat 返回 null，单独去掉 profile 的诊断才匹配。C2 声明 Main 和 Main10，未证实静态 HDR 元数据透传。内置显示器 supportedHdrTypes=[]，只有 NATIVE 色彩模式，DSI EDID 长度 0。下一步核实原厂色调映射、C2StreamHdrStaticInfo 和 drm_hwcomposer 的内屏能力来源，不能仅强开属性或强改传输位深。

本机证据 D:/capture/TB371FC-20261215-P0/P1V03/，见 zui-panel.txt、live-panel.txt、hdr-lookup.log、buffer-hdr.log、surface-hdr.log、hdr.hash、convert*.txt、full.log、final/。尚未验证 HDR 物理呈现。
