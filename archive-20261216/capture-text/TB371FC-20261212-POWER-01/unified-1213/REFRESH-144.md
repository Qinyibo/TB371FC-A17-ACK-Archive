# A17 刷新率设置待办 · 仅记录

机主反馈升级 A17 后在设置看不到 144 Hz 入口。C208 实机记录见 refresh-144.log。

- packages/apps/Settings/res/values/config.xml 第 631 行默认关闭 config_show_smooth_display。实机 cmd overlay lookup com.android.settings com.android.settings:bool/config_show_smooth_display 也返回 false。A17 Settings 的 display/PeakRefreshRatePreferenceController.java 第 90–95 行据此隐藏开关。
- 系统可见 60、72、120、144 Hz。SurfaceFlinger 选择 2944×1840，144 Hz，报告周期 6944444 ns。系统 min_refresh_rate 和 peak_refresh_rate 同为 144.0。采样时屏幕熄灭，DRM active=0，不能用选中模式证明正在物理扫描或应用满帧。
- 等统一构建之后再处理。核清设备 overlay 与用户设置持久值的来源，区分原生流畅显示开关与多档选择器。验证亮屏刷新、切档、重启持久、熄屏、功耗和掉帧。未改配置、设置或屏幕状态。
