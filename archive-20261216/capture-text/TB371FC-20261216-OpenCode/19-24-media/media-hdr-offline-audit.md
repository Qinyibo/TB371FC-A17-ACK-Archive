# #19–#24 Venus、10 位与 HDR 分层验收 · 离线证据核对

- 时间：2026-12-16（OpenCode-1216-A，接班号）
- 类型：纯离线证据/配置核对；未操作设备、未播放声音、未打开真实用户数据/受保护内容、未改源码/配置。
- 证据：V3.8 #19–24 条目；`D:/capture/TB371FC-20261215-P0/P1V01–P1V05/`、`P1V04/verified.json`、`P1V04/hdr-display-output.txt`、`USB3/Link01/Antutu01/stutter-*`、`Night-1216-0237/Recheck/Runtime/runtime-scan-01.txt`；产品 `aosp17/device/lenovo/tb371fc/venus/{media_codecs_c2.xml,Android.bp,a17-v4l2.patch,tb371fc-codec2-venus.rc}`、`device.mk`。

## #19 正式 MediaCodec HEVC 硬编未发布

- 事实：产品 `venus/media_codecs_c2.xml` 当前只有两个 Decoder（`c2.v4l2.avc.decoder`、`c2.v4l2.hevc.decoder`）和一个 Encoder（`c2.v4l2.avc.encoder`），没有 HEVC encoder；V3.8 记录独立候选有 `kHEVCEncoder`/`R/HEVC` 11 组正反例、独立回解 24/24，但系统正式服务未发布；旧 GOP=0 被拒、末帧/EOS 同到曾丢帧需持续校验。Main 8 位成功不等于 Main10 硬编。
- 缺口：不能只补 XML；需核 `external/v4l2_codec2/v4l2/V4L2ComponentStore.cpp`/Factory/组件名/接口/输入分配器/颜色/profile/level/实际 MediaCodec 服务选择与 HIDL 旧依赖，补 Main10/secure decoder 边界、异常输入/长稳与真实应用选码；当前无授权/证据不改产品 XML、不宣称 HEVC 硬编可用。

## #20 Venus 首次固件 fatal 与重载恢复

- 事实：V3.8 记录 SS03+UG01 上 Venus HEVC Main 硬编回解 1080p/2160p 各 30 帧、独立 Codec2 候选各 12 帧，像素/PTS/EOS 已核；切回硬解曾触发固件 fatal，因重载缺件未自愈，后用同机临时 11 个签名原件恢复并已清理（临时改搜索路径不能作为 ROM 修复）。PNO01/FW06 已补齐 `venus.mdt`、`b02–b10`、`b19` 共 11 份，PNO01 有 11/11 实机证据，设备记录当前仍是 PNO01。
- 缺口：初次 fatal 根因与重载路径未完全证明；压力测试前需再次确认切换根后固件可取得；正常重复打开、切编解、HFI、队列/缓存释放、remoteproc/首帧和恢复负例需安全验证，首个异常即停并保留证据，不故意制造崩溃。

## #21 4K 高帧率真实播放/呈现上限

- 事实：已有合成片 4K60 图层回调与 FrameTimeline 证据；4K120 的 7200 帧只是 ImageReader 收到，未证明物理呈现；真实视频素材帧率、持续 ≥60 秒、吞吐/呈现/丢帧/热降频需分开记录；现有 V3.8 `P1V01/02` 对应吞吐/呈现证据仅部分。
- 缺口：缺同源真实 4K30/60/120 素材、实际显示呈现/掉帧/热稳与 60 秒持续曲线，不能用 ImageReader 计数或 512×512 软件子任务替代 4K 真实播放；无人不外放声音、不读私人片源。

## #22 第三方播放器/跑分视频卡顿

- 事实：`USB3/Link01/Antutu01/stutter-*` 记录 AnTuTu 12.0.4 独立视频进程对 4K AVC/HEVC 创建两次 V4L2 组件，HEVC 第二段测试窗口有连续慢更新和频繁 GC；VRI 窗口更新率不等于解码帧率；须区分同源纯 Surface 解码与应用逐帧搬运/GC。
- 缺口：缺同源视频纯 Surface 解码 vs 应用逐帧搬运对照、真实第三方播放器（不读私人片源）与 codec/CPU/掉帧/热稳记录，不能把 512×512 软件子任务或单一跑分归因到 4K 硬解；需安全测试素材与授权。

## #23 内屏 SDR 与真实 10 位/色调映射

- 事实：`P1V04/verified.json` 记录 HDR10 静态测试像素/元数据 30 帧及 SDR 清零；`P1V04/hdr-display-output.txt` 内屏 activeMode 仍 `hdrOutputType=SDR`、`supportedHdrTypes=[]`，图层显示 `forceClientComposition=true`、dataspace=BT2020_ITU_PQ，但为 3840x2160 图层，面板侧 `hdr-panel`/输出证据需结合；V3.8 记录 `69d668bd4` 已验非加密 HEVC Main10 HDR10 自动选码、P010、BT.2020/PQ、静态 SEI、SDR 清除与切换，但内屏仍报 SDR，原厂 ZUI HDR 记录不证明当前物理 10bpc。
- 缺口：需分别核 HWC/DPU 色调映射、color mode/色彩范围、dataspace、DRM/面板物理 10bpc 与实测亮度、SDR→HDR→SDR 切换和亮度/功耗；禁止强开属性、强改链路位深或夸大 XML/能力声明；真实 10bpc 物理输出仍缺证。

## #24 HDR10+、加密内容与 DRM/Widevine

- 事实：V3.8 记录当前服务与包列表未查到 DRM/Widevine，商业加密内容和安全路径无实证；本次既有 `runtime-scan-01.txt` 同样记录 `media.drm` 服务未找到、DRM 包列表空。HDR10+ 动态元数据与加密 DRM 属不同能力，不能从一项缺失推出另一项一定不可用。
- 缺口：无授权与合法受保护内容时只能查能力，不能绕过 DRM、不虚报支持；HDR10+ 动态元数据/第三方真实流媒体需合法来源与显示链路证据，加密内容需 Widevine/DRM 包与证书/安全路径实际证据及授权；保持缺口标记，不改 framework/不注入 DRM 库。

## 离线裁定与下一步

- #19–#24 均无本轮可安全落地的代码/配置修改：产品仍保持当前 AVC/HEVC decoder + AVC encoder 列表与内屏 SDR 能力声明；不添加未验证 XML、不启 HEVC encoder、不写 HDR/DRM 属性。
- 下一步需安全测试素材/授权/现场：真实 4K 视频与第三方应用（无声、非私人内容）、HDR 物理亮度/10bpc 测量、HDR10+/加密 DRM 合法能力核验；#20 任何压力/崩溃复现须安全回退与人工/授权条件。报告归档 `D:/capture/TB371FC-20261216-OpenCode/19-24-media/media-hdr-offline-audit.md`。
