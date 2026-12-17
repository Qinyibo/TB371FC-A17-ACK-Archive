# TB371FC A17 C208 外放最大音量失真离线排查

2026-12-13。用户反馈音乐应用最大音量异常响且破音。收到反馈后只检查本机镜像、代码与历史记录，未访问设备，未播放、调音量、改参数、生成新外放镜像或刷机。将最大音量音质标为未通过。电话、蓝牙、USB、耳机与录音未纳入本次故障范围。

## 优先判断

音乐扬声器策略上限为 0 dB，板级 TDM 扩展不会再衰减。旧四扬声器调音定义了横竖屏各 20 个频带的失真控制。C208 的 AIDL 音效配置没有声明 DAP，也没有音乐后处理。先查板级输出余量与失真控制缺口。现有证据无法分离音源或播放器的削波、混音/重采样峰值、功放限幅和扬声器机械失真。无法据此认定扬声器已损坏，也没有测得安全上限。

## 可复核依据

1. C208 vendor 的 5 份策略和路由文件与 aosp17/device/lenovo/tb371fc/audio 逐字节一致。音乐外放通过 audio_policy_volumes.xml 引用 default_volume_tables.xml 的 DEFAULT_DEVICE_CATEGORY_SPEAKER_VOLUME_CURVE。归一化刻度 1、20、60、100 分别为 −58、−40、−17、0 dB。0 dB 表示此级没有额外衰减。旧 Lenovo ZUI 16.0.474 基底提取目录 /var/tmp/tb371fc-audio-vendor/root/etc 也是该曲线，不能归咎于上限被改大。Config.cpp 的引擎配置选择与应用当时的实际路由须和静态表分开。没有故障当刻的运行日志。
2. music02/luna-live/pcm-00.txt 至 pcm-11.txt 是先前成功播放的汽水音乐记录。活动轨 56 的 G、PortVol 均为 −33 dB，左右增益 0 dB。这两个读数不可相加。旧验收覆盖了 PCM 写入和听到声音，没有覆盖峰值余量。从同一信号 −33 dB 到 0 dB，数字幅值倍率约 44.7，不能换算成实际声压或听感。
3. 取 0004-tb371fc-speaker-rotation.patch 的 SpeakerLayout.h，主机用 g++ -std=c++17 -O2 -Wall -Wextra -Werror 运行 aosp17/kernel/audio/m1/playback/rotation_test.cpp。四种朝向和 S16 正负边界通过，输出槽是 L 或 R 原样复制，不会在这一步求和溢出。无法排除混音之前或之后的失真。TX_DEC0 与 ADC1 是录音控件，不调整。
4. C208 模块与 /var/tmp/tb371fc-sync-1207-build/modules/tfa/snd-soc-tfa98xx.ko 逐字节相同。init.tb371fc.audio.rc 指定 QS。按照同目录 tfa98xx_parameters.h 的 TfaFileDsc 与 TfaVolumeStepMax2File 解析容器，核过外层与各 VP3 CRC。0x34 至 0x37 的 music 都只有一个音量步，vstep=0 是唯一合法值。tone02/kernel0.txt 是过去的提示音记录，四路 48 kHz / 16 位，均通过校准读取。不能证明大动态音乐下的保护工作正常。不要改 MTP、标定值、功放寄存器、vstep 或容器。
5. C208 /vendor/etc/dolby/dax-default.xml 的 speaker_landscape 和 speaker_portrait 都声明 4 通道、48 kHz、regulator-enable=true、regulator-speaker-dist-enable=true。旧 audio_effects.xml 的 music 仅明确挂 music_helper 和 dlb_music_listener，不能据此证明原系统一定运行 DAP。实际 A17 的 com.android.hardware.audio.apex 已离线展开，etc 没有内置音效 XML，effect 服务含 audio_effects_config.xml 字符串，对应 hardware/interfaces/audio/aidl/default/EffectMain.cpp。C208 同名文件未声明 DAP 或 postprocess，只有可用动态处理库也不代表已启用。其他分区覆盖和应用自行创建的音效没有验证。

## 后续边界

先设计仅针对内置扬声器 MUSIC 的单调增益曲线，保留低档分辨率及峰值余量。独立验证横竖屏、设备切换、铃声和其他流是否共用最终音量组。保留所有功放原厂约束，禁止全局压低、二进制移植旧音效、简单截幅或直接挑一个值宣称安全。若仍需分频段保护，以有实测依据的原生处理为目标。本次没有应用任何修改，后续不得用满音量重现，需另行授权并有受控声学测量。

## 离线复核

在 WSL 从本目录运行 python3 -B speaker-audit.py /var/tmp/tb371fc-power-1212a/m3-memory/venus/c208/stage/vendor。脚本只读，使用 Python 标准库，检查镜像内容、TFA 数据和历史采样。speaker-audit.log 还包含独立主机测试与旧内核记录摘录。没有采集媒体。