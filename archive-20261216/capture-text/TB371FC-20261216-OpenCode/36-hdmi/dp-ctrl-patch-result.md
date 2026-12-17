# #36 DP 训练失败回滚 · 隔离最小补丁与静态构建结果

- 时间：2026-12-16（OpenCode-1216-A，接班号 54）
- 类型：隔离离线补丁 + 隔离 overlay 编译验证；未改原始干净树、未改产品 Git 树、未刷入、未上机。
- 输入基线：`/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean/src/drivers/gpu/drm/msm/dp/dp_ctrl.c`（SHA256 `2f968ae23b8188b476493d9c702aea3026b3cb4bd0e9c2bba086a5178d534eac`）；原 `dp_ctrl.o` SHA256 `b9bbd955bfbc63c7f58ea1ea8df7bc9a3733edaa8ae0de3b3c2e1ba1254dcf7d`。
- 候选补丁：`D:/capture/TB371FC-20261216-OpenCode/36-hdmi/dp-ctrl-retrain-rollback.patch`
  - SHA256 `1e3f7f73b1c0a9ac58cfbcbb09ebc57bc7b7fb3fe826792bc33ec26a3b38adf4`
  - 仅修改 `drivers/gpu/drm/msm/dp/dp_ctrl.c`，3 个 hunk：
    1. `msm_dp_ctrl_enable_mainlink_clocks()`：检查 `phy_configure()`、`phy_power_on()` 返回值；失败立即报错返回，不再无条件继续使能 link clock/训练。
    2. `msm_dp_ctrl_on_link()`：检查 `msm_dp_ctrl_core_clk_enable()` 返回值；失败返回错误。
    3. `msm_dp_ctrl_on_stream()`：接收并检查 `msm_dp_ctrl_link_retrain()` 返回值；失败时清除训练 pattern、按状态关闭 pixel clock、`dev_pm_opp_set_rate(..., 0)`、调用 `msm_dp_ctrl_deinitialize_mainlink()` 撤销 mainlink/link clock/PHY，直接返回错误，不写 `SEND_VIDEO`。

## 隔离验证
- 使用 `dp36_build_iso.sh` 在独立 overlay `dp36-iso-1216` 内应用补丁（`patch --batch --forward --fuzz=0`，dry-run 与 apply 均通过）。
- 编译命令使用与 #04 相同的内核工具链与构建参数（clang r596125，`ARCH=arm64 LLVM=1`，`KCFLAGS="-Werror ..."`），目标 `drivers/gpu/drm/msm/dp/dp_ctrl.o`，退出码 0，日志 `build-dp-iso.log` 无 warning/error（`-Werror`）。
- 隔离产物：
  - `D:/capture/TB371FC-20261216-OpenCode/36-hdmi/dp_ctrl.o.candidate` SHA256 `dd721f08ee0e165b855d3a65043e37bea5ce71239e348f5d5bc0fe880fe26eb0`（472,456 B）
  - `D:/capture/TB371FC-20261216-OpenCode/36-hdmi/dp_ctrl.c.candidate` SHA256 `5d75f623d9494b15e47e8e4cbbaefa4f45e67b9d019c3a556b4d585e52fe7c00`
- 原始干净树复核：源文件 SHA256 仍为 `2f968ae2...`，`dp_ctrl.o` 仍为 `b9bbd955...`（`ORIG_SRC_UNCHANGED=yes`、`ORIG_OBJ_UNCHANGED=yes`）。

## 未覆盖/边界
- 本补丁只完成静态构建与逻辑审计，不代表真机通过；未提交、未生成 boot 镜像、未在设备运行。
- `msm_dp_ctrl_deinitialize_mainlink()` 内 `phy_power_off/phy_exit/phy_init` 返回值、以及 `dp_display.c` 的 `host_phy_init` 失败回退仍未改，需另立最小单变量评审；当前不扩大补丁面。
- 带坞/DP 训练失败仍属危险场景，需 #04 安全条件和专项复核后再考虑真机验证；禁止带坞息屏/合盖/自动重训。
