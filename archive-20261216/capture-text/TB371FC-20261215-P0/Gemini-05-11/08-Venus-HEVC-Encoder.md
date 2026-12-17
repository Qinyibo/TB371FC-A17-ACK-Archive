# 08 · HEVC 硬编已可单测，怎样原生接入 Codec2 并处理 Venus 重载失败

请作为独立工程师交叉核查，仅使用本文件中的现场材料与可查证的公开上游资料。机型是联想小新 Pad Pro 12.7 2023，TB371FC / spinel，骁龙 870（SM8250-AC），AOSP 17 QPR2，ACK 6.18.65，机内 UFS 直启。截至 2026-12-15，在机组合 WR01 boot + UG01 vendor。WR01 相对 SS03 的启动包只变更 ath11k.ko。文中早期测量只代表各自版本。文件可独立阅读，你没有本机、固件或私有仓库访问权。

目标是原生、稳定、可复现、方便社区移植。只做分析，禁止操作设备、改分区或索取凭据。不要引入常驻看门脚本、固定延时、隐性回退、吞错、全局替换库、虚假能力声明、降低安全或热保护。不要建议重新开发已验通的部分。

## 本题是编码和恢复，不是播放器解码卡顿

平台有 /dev/video1 的 Venus 编码能力。Android 现行服务只列出 AVC 硬编。HEVC 在独立验证进程可用，未进入正式服务。请分别定位能力发布缺口、固件首次异常与固件重载失败，不要把三者归为同一根因。

## 实机结果

Android 枚举和完整格式查找原文。default=null 仅表示当时请求参数无匹配，不能解读成没有 HEVC 软件编解码器。

```text
video/avc c2.v4l2.avc.encoder HW=true SW=false
video/avc c2.android.avc.encoder HW=false SW=true
video/avc width=1920 default=c2.v4l2.avc.encoder
video/avc width=3840 default=c2.v4l2.avc.encoder
video/hevc c2.android.hevc.encoder HW=false SW=true
video/hevc width=1920 default=null
video/hevc width=3840 default=null
```

- H.265 Main 8 位直接 V4L2 编码，1920×1080 和 3840×2160 各 30 帧，逐帧 PTS、EOS、FFmpeg 与板端硬解像素哈希 60/60。GOP=0 负例拒绝，同会话六项参数设置和读回成功。另有独立 Codec2 候选两种尺寸各 12 帧。独立进程没有替换系统库、没有注册正式服务。
- 切回硬解时发生过一次固件 fatal。运行阶段缺少 11 个重载所需文件。临时提供同机签名原件后日志显示 recovered，采集程序退出 124，临时路径已撤销。恢复只证明固件可重新加载。不能据此断定首次 fatal 原因，也不能写全流程通过。

```text
[ 9606.622785] qcom-venus aa00000.video-codec: SFR message from FW: QC_IMAGE_VERSION_STRING=VIDEO.VPU.1.0-00115-PROD-1 Err_Fatal - Z:/b/venus_proc/venus/encoders/src/venus_venc_host_driver.c:8706:aad8d
[ 9607.908718] qcom-venus aa00000.video-codec: System error has occurred, recovery failed to boot Venus
[ 9606.880548] qcom-venus aa00000.video-codec: Direct firmware load for qcom/tb371fc/venus.mdt failed with error -2
[ 9710.320231] qcom-venus aa00000.video-codec: system error has occurred (recovered)
```

**当前板级 media_codecs_c2.xml 的 Encoders 段**

```text
   22      <Encoders>
   23          <MediaCodec name="c2.v4l2.avc.encoder" type="video/avc">
   24              <Limit name="size" min="128x128" max="3840x2160" />
   25              <Limit name="alignment" value="2x2" />
   26              <Limit name="block-size" value="16x16" />
   27              <Limit name="bitrate" range="1-120000000" />
   28              <Limit name="frame-rate" range="1-60" />
   29          </MediaCodec>
   30      </Encoders>
   31  </MediaCodecs>
```

**板级 device.mk 已有源码更改 a009abc75，未刷新到当前 Vendor**

```text
   99  # MHI resume and Venus subsystem recovery can request firmware again
  100  # after switch_root. Use the same pinned files as the first-stage loader.
  101  tb371fc_data += $(patsubst lib/%,%,$(filter lib/firmware/ath11k/QCA6390/hw2.0/% \
  102      lib/firmware/qcom/tb371fc/venus.%,$(file <device/lenovo/tb371fc/migration/first-stage/firmware.sha256)))
  103  PRODUCT_COPY_FILES += $(foreach item,$(tb371fc_data),\
  104      vendor/lenovo/tb371fc/proprietary/$(item):$(TARGET_COPY_OUT_VENDOR)/$(item))
```

## 需要判断

1. 如何限定第一阶段和正常启动后的固件都来自同一份签名输入，核对 firmware_class 搜索顺序、真实挂载、标签、散列与消费者？在不人为触发固件崩溃的条件下，先如何验明正常重载路径？必须明确哪些恢复结论不能提前宣布。
2. 围绕 AOSP external/v4l2_codec2、组件工厂、服务注册、Codec2 参数、media_codecs_c2.xml 和 Android 默认查找，列最小原生接入点。怎样保证不虚报 profile、level、帧率或分辨率？
3. 设计两个独立验证阶段，先固件交付，再编码服务发布。核对编码→解码与反向切换、EOS、flush、释放再开、无效参数失败后恢复、像素/PTS 及反压。严禁额外常驻进程、私有兼容桥、改系统全局库、启用旧 OMX、伪造能力、强制崩溃复现。

## 请按这个格式交付

开头给一句裁定。接着只列两个最有区分力的假设、各自的关键反证。选下一轮唯一首选实验，写清不变量、要采的字段、时钟、通过和失败条件、如何还原。给最小原生改动位置及不应修改的层。资料请链接到明确版本的上游代码或提交，前提不符时说明。缺证直接标明，区分推测、代码事实与实机事实。控制在一页以内，避免泛泛排查清单。
