# HWUI01 · 待验证工作树

2026-12-15。Git HEAD 43cf89632。BoardConfig.mk 的 TARGET_USES_VULKAN 和 check-vendor.py 的新增属性检查尚未提交。保留原两份未提交的 SELinux 文件。最新组合为 WiFi01 + HWUI01，TWRP 回读 109223936 B，3e8e865b507e118c2cfbff5895dd0b13f39cdf37bb4f4dc1989d2dc706bcd192。只改了 ro.hwui.use_vulkan=true，由 build/make/core/sysprop_config.mk 的板级开关定义。RC01、HWC01、TU01、HWUI01 均为单变量试验包，统一冷构建需补齐。TU01 是最后提交过的驱动候选。不要把 HWUI01 判为全绿。

## 证据

本目录的 default_test.py、compare.py、app_compare.py、drm-real.py 在 Windows 主机使用，轨迹用 WSL 里的 ~/.local/share/perfetto/prebuilts/trace_processor_shell-* 以 frames.sql 导出，再运行 frame_stats.py。仅对有完整窗口的轨迹计数，Full 和 Partial 为分子，Unknown 保留在总数。桌面每项独立预热后 3 组，浏览器和市场 6 次滑动。较早 CSV 如果没有 trace_start 与 trace_end 需重新导出。

- HWC01 + Turnip 配置规则后，Jelly 同页 webgl 和 webvk 为 112/882 与 17/987。独立指定管线测量。HWUI01 首次默认 Jelly 的页面载入检查未过，无成绩。
- HWUI01 开机默认，SystemUI、Launcher3、Settings、应用商店均为 Skia Vulkan。market-frame 为 40/934。hwui01-scenes 竖屏桌面 4.79%、设置 0.63%、返回 67.72%、最近任务 70.41%。hwui01-warm 依次为 5.26%、0.21%、55.94%、74.19%。
- 只热切 SF Vulkan 的 fullvk 更差，不固化。受控重启 SurfaceFlinger 引发 353.601 秒时 PID 6014 DeadSystemException，保留此异常记录。恢复 SF GL 并只让 HWUI 走 GL 的 samegl 依次为 21.55%、11.67%、29.27%、78.43%。已撤销两项临时调试属性，重启用户空间使默认配置生效。图层缓存热测 hwui01-cache 前两项未改善，脚本在第三项前重复检查初态失败，已去掉重复检查。已恢复 Planner disabled。不得重复同一实验。
- 运行态 GPU 跟踪 hwui01-page、hwui01-return0/1/2、hwui01-recents。返回动画期间 SurfaceFlinger 单次 GPU 提交最大约 8.6 ms，多任务约 7.4 ms。大量 GPU 时间已到 669/670 MHz。两个 qcom-bwmon 在位。A650 GMU 固定 DDR 表只有 off 项，实际 DT 无 GPU 带宽 OPP。不能据此认定欠投票，ICC 汇总见 2147483647，需对照实际 DDR、DPU、帧队列和 GPU 同步时序。
- 后续用同场景帧时间和 fence/带宽定位动态缩放与多层过绘，保留动画与原生 144 Hz。不要只调单应用，不盲开 UBWC。板级默认 Vulkan 对返回动画有回归，未修复前不提交。WLAN 控制变量仍待 AP TSF 小于本机 uptime 的自然复测，硬件 PNO 只有 WoW net detect，缺运行态 sched_scan_start。
