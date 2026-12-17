# 高音量媒体外放 · 离线核查

全程只读主机源码、已构建物及本机固件副本。未操作平板，没有播放或生成音频，未改存量镜像、功放参数、MTP、控制节点及用户设置。下述工作是离线复核和降幅候选，不能当作声学验收。

## 有证据的部分

- [镜像核对](routes.log) 将合并检查包 Vendor35 的 9 个音频 XML 逐份对照工作树。当前 A17 的 audio_policy_configuration.xml 通过 XInclude 引用 audio_policy_volumes.xml 和 default_volume_tables.xml。RC9 平台相关 etc 目录和 Vendor35 的 etc 没找到单独的 audio_policy_engine_configuration.xml。AIDL Config.cpp 优先解析引擎文件，其次由 AudioPolicyConfigXmlConverter 取音量组，后者可同时解析 ref 或直接 point。现有 XML 未启用全局 music 后处理，未证明应用或 DSP 没有自己的处理。
- 外放 mixer 路径仅连接 MultiMedia1 与 PRIMARY_TDM_RX_0，未配置外放音量增益。TX_DEC0 和 ADC1 是麦克风输入路径。实际内核源在 TB371FC 路径上选择唯一的 48 kHz music profile，不能据此推断功放响度或线性范围。
- 直接包含 AOSP 构建使用的 SpeakerLayout.h，按 480 帧分块，遍历 PCM16 全域以及同相、互补两种立体声输入，覆盖四种旋转、非对齐缓冲和尾边界。[2,097,152 个输出值](pcm.log) 全部与预期单个源样本相等，无叠加或算术放大，ASan/UBSan 检查完成。[原有旋转测试](rotation.log) 亦通过。此验证没有覆盖 Android 上游混音、采样率转换、DSP 和实际扬声器。
- 旧版外放曲线顶端为 0 dB，没有预留数字衰减。0 dB 本身不是破音证据。缺少事发时的轨道数据和声学测量，不能认定播放器、混音器、功放限幅或物理单元中的具体一环。

## 最小改动及复测

[单文件候选](speaker-policy.patch) 复用之前的外放降幅提案。它只将 AUDIO_STREAM_MUSIC 的 DEVICE_CATEGORY_SPEAKER 从共享曲线改为专用曲线。两套展开后的 A17 XML 均通过 [AOSP XSD](schema.log)。[70 条曲线和 10,197 个有效索引算例](curve.log) 验证仅媒体外放有变化，前 80% 的归一化范围保持原值，顶端逐步收敛到 −6 dB。以默认 0–15 档为例，12、13、14、15 档相对原曲线分别变化 0、−1.80、−3.90、−6.00 dB。最大数字幅度约为原来的 50.1%，不代表人耳响度减半。实际 UI 档数与输出设备策略仍应以运行系统为准。

保持单独候选，未加入合并检查包。正式测试只允许在低音量下回归普通音乐、暂停恢复和四向声道，高音量问题继续只做离线分析。不得以数字曲线为理由播放满幅或最大音量测试。

离线复跑目录为 Ubuntu-24.04 的 /mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/audio36，使用主机 AOSP xmllint --nonet --xinclude --noxincludenode 展开两份配置，再运行 python3 curve.py 加上述目录。full-range.cpp 使用 g++ -std=c++17 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined -fno-sanitize-recover=all，包含路径为 AOSP 的 hardware/interfaces/audio/aidl/default。独立审查 d518f2195246a1cc85c4887d35dbbaf0 的曲线计算与本机结果相符。
