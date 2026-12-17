# #36 DP 训练失败回滚 · 按 Gemini 复核意见修正的 v2 隔离候选

- 时间：2026-12-16（OpenCode-1216-A，接班号 102）
- 类型：离线补丁修改 + 隔离 overlay `-Werror` 编译；**未刷入、未上机、未带坞测试**。
- 触发：Gemini 20261216 response 对 v1 判“需修改”：`on_stream` 直接 `deinitialize_mainlink()` 与 DRM bridge 生命周期冲突，后续 disable 可能二次关钟/OPP/PHY；`enable_mainlink_clocks()` 部分失败可能泄漏时钟/OPP；三个 hunk 跨阶段关联过重。v1 原文件保持未改。

## 1. v2 修改（基线 `clean/src/drivers/gpu/drm/msm/dp/dp_ctrl.c`）

- 基线源 SHA256 `2f968ae23b8188b476493d9c702aea3026b3cb4bd0e9c2bba086a5178d534eac`
- 新补丁：`D:/capture/TB371FC-20261216-OpenCode/36-hdmi/dp-ctrl-retrain-rollback-v2.patch`
  - SHA256 `4e0d2428b9e782f45670ac2f5632039a186b6c5ba60d86c3ef1a49a1477001cc`
- 新候选源：`dp_ctrl.c.v2` / `dp_ctrl.c.v2.candidate`
  - SHA256 `58abd9405283b11a9e0a6426fc32c6e372256e2e0261a68ca3cbca4d918b6210`
- 三个 hunk 的修正：
  1. `msm_dp_ctrl_enable_mainlink_clocks()`：检查 `phy_configure()`、`phy_power_on()`、`dev_pm_opp_set_rate()`、`msm_dp_ctrl_link_clk_enable()` 返回值；
     - `phy_configure/phy_power_on` 失败立即返回（尚未设置 OPP/link clock）；
     - `dev_pm_opp_set_rate()` 失败则 `phy_power_off()` 后返回；
     - `link_clk_enable()` 失败则回滚 `dev_pm_opp_set_rate(..., 0)` + `phy_power_off()` 后返回，避免半开 OPP/PHY 泄漏。
  2. `msm_dp_ctrl_on_link()`：检查 `msm_dp_ctrl_core_clk_enable()` 返回值，失败返回 `rc`。
  3. `msm_dp_ctrl_on_stream()`：捕获 `msm_dp_ctrl_link_retrain()` 失败；失败时仅清训练 pattern、关闭 pixel clock 并清 `stream_clks_on`，**不再调用 `deinitialize_mainlink()`，也不再写 OPP 为 0，不写 `SEND_VIDEO`**；mainlink/link clock/PHY 资源留给 `on_link` 失败路径或统一 `dp_ctrl_off()`，避免与后续 DRM disable 二次关闭。
- 未改 `deinitialize_mainlink()` 内部 `phy_power_off/phy_exit/phy_init` 返回值，也未改 `dp_display.c` `host_phy_init` 失败回退；仍按原边界留待独立单变量评审。

## 2. 隔离验证

- overlay：`/mnt/aosp17/tb371fc-p0-clock-1215/dp36-v2-iso-1216`；`patch --forward --fuzz=0` dry-run+apply 成功；修补后源与 `dp_ctrl.c.v2` 字节一致。
- clang r596125、`ARCH=arm64 LLVM=1`、`KCFLAGS="-Werror ..."` 编译 `drivers/gpu/drm/msm/dp/dp_ctrl.o` 成功（日志 `build-dp-v2-iso.log`），候选对象：
  - `dp_ctrl.o.v2.candidate`（472,504 B）
  - SHA256 `b068c8b35e17b4c3a0854b1606fc32ac7664ee5ba0e5be5aff1267abf9bb33af`
- 原 clean 树源与 `dp_ctrl.o` 哈希未变（`ORIG_SRC_UNCHANGED=yes`、`ORIG_OBJ_UNCHANGED=yes`）；v1 候选哈希未变。
- 未做运行时/真机验证；此 v2 仍需 Gemini 再次复核（特别是 `on_stream` 失败后由 DRM off 统一释放的对称性、`enable_mainlink_clocks` 的 PHY 回滚语义、lock/clock 计数），禁止直接刷入或带坞测试。
