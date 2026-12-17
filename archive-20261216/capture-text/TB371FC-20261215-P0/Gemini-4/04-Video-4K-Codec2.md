# 04 · 安兔兔 4K 解码测试肉眼卡顿，如何区分播放器处理和硬解吞吐

请独立审查这个问题。设备为联想小新 Pad Pro 12.7 2023（TB371FC / spinel，骁龙 870 SM8250-AC，Adreno 650），AOSP 17 QPR2 + ACK 6.18.65，UFS 直启。当前实机组合为实验内核 SS03 和原生 Vendor UG01。以下材料来自本机 2026-12-15 的采集及对应源码。你没有设备或仓库访问权，直接依据文中材料和公开上游源码交叉排查，缺证请标明。

请按“最可能原因与证据 → 最强反例 → 下一次只改一个变量的实机实验 → 何种结果推翻判断 → 最小源码改动与回退”回答。请优先给能区分假设的实验，列可核实的源码文件、函数和上游链接。不要把未知硬件行为讲成定论。测试时保护用户数据、调试通道和既有功能。禁用常驻保活、盲重试、固定延时、吞错、全局降性能、私有兼容桥和修改上游 Android framework。只做分析，不执行设备操作。

## 核心问题

安兔兔 12.0.4，图形组件 com.antutu.benchmark.full.lite 12.0.4。机主报告测试画面卡顿。请从真实 Android 应用到 Qualcomm Venus 的整条链路定位，判断要先测解码器、CPU 拷贝、应用 GC、输出 Surface，还是合成与显示。目标是正常播放器也流畅，禁止给跑分应用做专属白名单。

- Android 视频栈为 AOSP MediaCodec → Codec2 → 开源 v4l2_codec2 → Venus，内屏双 DSI。真实视频进程 PID 17304 先后创建两次 4K AVC 和两次 4K HEVC 组件。早前主进程看到的 c2.android.hevc.decoder 与 dav1d 是单独的 512×512 子任务。
- 同一轮跑分最终显示 1073768 分，CPU 383360，GPU 125738，MEM 269623，UX 295047。分数本身不能换算为视频吞吐。采样期间 1642 至 1751 秒，CPU4–7 热点最高 56.8°C，GPU 38°C，CPU7/GPU 频率上限 3187200 kHz / 670 MHz。每 5 秒读一次，不排除短时波动。无线 ADB 在 1758.69 秒之后失联，不能据此推断解码故障。
- 同机早一版 P1V02 的合成 HEVC 4K60 Surface 循环实测 3600 帧回调，FrameTimeline 中间窗口约 60.034 fps。测试片和版本不完全相同，不能冒充本轮对照。旧 4K120 仅有 ImageReader 证据。

## 设备原始摘录

```text
  1636.941 17304 17355 I CCodec  : Created component [c2.v4l2.avc.decoder] for [c2.v4l2.avc.decoder]
  1636.953 17304 17355 D CCodecConfig:   c2::u32 raw.size.height = 2160
  1636.953 17304 17355 D CCodecConfig:   c2::u32 raw.size.width = 3840
  1642.168 17304 17412 I CCodec  : Created component [c2.v4l2.avc.decoder] for [c2.v4l2.avc.decoder]
  1642.174 17304 17412 D CCodecConfig:   c2::u32 raw.size.height = 2160
  1642.174 17304 17412 D CCodecConfig:   c2::u32 raw.size.width = 3840
  1694.917 17304 18031 I CCodec  : Created component [c2.v4l2.hevc.decoder] for [c2.v4l2.hevc.decoder]
  1694.925 17304 18031 D CCodecConfig:   c2::u32 raw.size.height = 2160
  1694.925 17304 18031 D CCodecConfig:   c2::u32 raw.size.width = 3840
  1699.967 17304 19066 I CCodec  : Created component [c2.v4l2.hevc.decoder] for [c2.v4l2.hevc.decoder]
  1699.980 17304 19066 D CCodecConfig:   c2::u32 raw.size.height = 2160
  1699.980 17304 19066 D CCodecConfig:   c2::u32 raw.size.width = 3840
```

从 dumpsys media.metrics 取同窗口 4K 记录，保留原字段。存在 unknown 样本，不能把 latency.avg 直接取倒数当 FPS。

```text
codec=c2.v4l2.avc.decoder color-format=2135033992 height=2160 latency.avg=123667 latency.max=237168 latency.n=116 latency.unknown=338 output-surface=1 vencode.bytes=5677793280 vencode.durationUs=15066666 vencode.frames=453 video.input.frames=452 width=3840
codec=c2.v4l2.avc.decoder color-format=2135033992 height=2160 latency.avg=618737 latency.max=1002080 latency.n=116 latency.unknown=338 output-surface=1 vencode.bytes=5677793280 vencode.durationUs=15066666 vencode.frames=453 video.input.frames=452 width=3840
codec=c2.v4l2.hevc.decoder color-format=2135033992 height=2160 latency.avg=75662 latency.max=448921 latency.n=279 latency.unknown=184 output-surface=1 vencode.bytes=5790597120 vencode.durationUs=15366666 vencode.frames=462 video.input.frames=461 width=3840
```

应用窗口 VRI-VideoDecodeTestActivity 的 SurfaceFlinger --latency 返回首行 20833332 ns。以下按第二列计算，仅代表这个窗口的更新，不能判定独立视频图层的帧率。

```text
窗口 1701.784–1738.555 秒，42 个间隔，min 750.00 ms，median 878.47 ms，max 1159.72 ms
前 8 个间隔 ms: 1159.724, 895.834, 881.946, 902.776, 895.833, 916.669, 1118.056, 999.999
```

1642.055–1750.538 秒内，视频进程有 909 条 GC freed 日志，另计 32 条 Waiting for a blocking GC Explicit。抽样单次 GC 总时长约 4–5 ms，不能直接解释接近一秒的更新间隔。453 帧与 462 帧的字节统计各自平均 12533760 B/帧，符合 3840×2176×1.5 的量级。只凭大对象大小接近不能认定有逐帧回读。

```text
  1748.740 17304 17304 I te:video_decode: Explicit concurrent mark compact GC freed 100KB AllocSpace bytes, 1(11MB) LOS objects, 66% free, 3115KB/9259KB, paused 17us,237us total 4.324ms
  1748.857 17304 17304 I te:video_decode: Explicit concurrent mark compact GC freed 108KB AllocSpace bytes, 2(23MB) LOS objects, 66% free, 3115KB/9259KB, paused 19us,276us total 5.166ms
  1750.199 17304 17304 I te:video_decode: Explicit concurrent mark compact GC freed 108KB AllocSpace bytes, 2(23MB) LOS objects, 66% free, 3115KB/9259KB, paused 18us,254us total 4.872ms
gc,blocking 909 32 1642.055 1750.538
```

**frameworks/av/media/libstagefright/MediaCodec.cpp，注意 isUsingOutputSurface 的赋值位置和历史命名的计数器**

```cpp
// L2434–2450
void MediaCodec::statsBufferReceived(int64_t presentationUs, const sp<MediaCodecBuffer> &buffer) {

    CHECK_NE(mState, UNINITIALIZED);

    // NOTE: these were erroneously restricted to video encoders, but we want them for all
    // codecs.
    if (android::media::codec::provider_->subsession_metrics()
            || (mDomain == DOMAIN_VIDEO && (mFlags & kFlagIsEncoder))) {
        int32_t flags = 0;
        (void) buffer->meta()->findInt32("flags", &flags);

        // some of these frames, we don't want to count
        // standalone EOS.... has an invalid timestamp
        if ((flags & (BUFFER_FLAG_CODECCONFIG|BUFFER_FLAG_EOS)) == 0) {
            mBytesEncoded += buffer->size();
            mFramesEncoded++;
// L5738–5749
                uint32_t generation = mSurfaceGeneration;
                format->setInt32("native-window-generation", generation);
            } else {
                // we are not using surface so this variable is not used, but initialize sensibly anyway
                mAllowFrameDroppingBySurface = false;

                handleSetSurface(NULL);
            }

            mApiUsageMetrics.isUsingOutputSurface = true;

            if (flags & CONFIGURE_FLAG_USE_BLOCK_MODEL ||
```

## 请优先回答

1. color-format=2135033992 即 YUV420Flexible，output-surface=1 是否足以证明直出 Surface？如何在不改应用、不读取私人视频的前提下确认 ByteBuffer、ImageReader、TextureView 或独立 Surface 的实际消费者？
2. 请提供一次短时间 Perfetto 加 MediaCodec 指标采集方案，能对齐输入 PTS、V4L2 QBUF/DQBUF、C2 output、应用取帧/释放、GC 停顿、GPU fence、真正显示图层的 present。若应用有意提前跑满解码再做慢速帧校验，怎样识别？
3. 同编码、分辨率、位深、帧数和温度条件下，如何设计 Surface 直出与 CPU 可读输出的最小对照？给可量化的归因和停止条件。禁止关闭 GC、调小视频尺寸、跳帧计成功、绕开色彩/元数据校验或改 framework 糊弄计数。
