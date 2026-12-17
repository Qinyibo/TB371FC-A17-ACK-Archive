# M3 · 天马上屏档位复核

## 现机可证明的部分

- [Android 快照](android.log) 中 DPMS 为 Off，HWC 与 Android 报告的档位只有 60、120、144 Hz。SurfaceFlinger 报告三个独立组，分别是 3、2、1。此时策略允许区间为 144–144 Hz，allowGroupSwitching=false。activeMode 是熄屏时保留的逻辑配置，不能用于证明正在刷新。
- [驱动交叉检查](crosscheck.log) 用面板源码的 clock、htotal、vtotal 计算，与两层枚举一致。锁定的外部 drm_hwcomposer 按独立配置组初始化，HwcDisplay.cpp 的 SetConfigGroupsForActiveConfig 通过 TestAtomicCommit 验证无缝切换后才可能并组。没有合并组或改写系统设置。
- [同机只读 DTBO](tianma.log) 头部 14 项中，13 项存在 spinel_tianma_nt36532 配置，均列出 120、144、60、30 Hz。NT36532 基准时序为单链路 1472×1840，双链路合计 2944×1840。未发现 72 Hz 原厂档位，不能证明面板一定不支持，也不能以 144 Hz 下的 72 fps 代替。原目标保留为待查，30 Hz 同样没有被当前内核提供。
- A17 的 PeakRefreshRatePreferenceController.setChecked 只写 PEAK_REFRESH_RATE，高刷开关不是多档选择器。开发者选项 ForcePeakRefreshRatePreferenceController 写 MIN_REFRESH_RATE。当前两个值都为 144.0，未查明写入来源。显示 HAL 报告分组不同，亮屏后需验证是否实际完成模式切换。

## 现场复测

[测量源码](scanout.c) 使用 DRM CRTC 序列事件，读取相隔至少 36 帧的时间戳，与当前时序计算结果相差超过 1% 即报错。读取 connector 时传入非零 count_modes，避免主动探测。检测屏幕状态、实际分辨率、开始与结束模式一致性。不设置刷新率，不做 modeset。[熄屏负例](off.log) 已在平板上验证，程序在打开 DRM 之前返回状态 3，临时文件已清理。亮屏正例未执行，不能保证当前的 DRM 访问或序列事件支持。

由主力在此目录以 python run.py 加已验证的 adb.exe 绝对路径和 On 运行。脚本要求本机 Android 已开机且屏幕亮着。每档同时保留设置项、DisplayManager、SurfaceFlinger、DRM 时序与实测 VBlank 频率。VBlank 证明控制器的扫描节奏，屏幕视觉质量与 App 渲染帧率另验。不要在本轮变更用户保存的刷新率设置。
