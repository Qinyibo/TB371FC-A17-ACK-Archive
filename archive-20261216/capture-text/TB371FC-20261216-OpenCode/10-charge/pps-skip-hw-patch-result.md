# #10 SMB1396 禁用时跳过寄存器写入 · 隔离增量补丁与验证结果

- 时间：2026-12-16（OpenCode-1216-A，接班号 63）
- 类型：隔离离线补丁 + overlay 内核模块编译 + 主机夹具测试；未改原始干净树、未改产品 Git、未刷入、未启泵/提压。
- 前置候选：`D:/capture/TB371FC-20261215-P0/PPS-Feedback01/pps-feedback.patch`（SHA256 `48ddfbccc6db1b880056363215d2596b1c46194d2cb52dce5cdb37b16d7ede13`）已解决 MM8013 电流符号契约（`ibat_ma = -(ibat_ua / 1000)`）及 VBUS/TCMP/故障/电流反馈等保护问题，本轮不重复；本补丁只解决禁用状态下仍无条件写 SMB1396 寄存器的问题，作为其增量候选（基线为 `PPS-Feedback01/new.c`，SHA256 `49d675d133c811c8a8d0eedc46ee27dcfa9f63733489b2ff27095b82acaa340a`）。

## 补丁
- `D:/capture/TB371FC-20261216-OpenCode/10-charge/pps-skip-hw-when-disabled.patch`
- SHA256 `b90663a4edaf5ed20d65fa3966d627afd547a302d1bd140a24f87664603ce553`
- 路径：`a/pps/tb371fc_smb1396_pps.c`（对 `oot` 目录 `patch -p1`）
- 4 处修改：
  1. 结构体增加 `bool hw_initialized`；
  2. `tb371fc_smb1396_probe()` 仅在 `enable` 为 true 时调用 `smb_hw_init()` 并置 `hw_initialized=true`；`enable=false` 时探测阶段不做任何寄存器写入；
  3. `smb_poll_work()` 在 `enable=true` 且 `hw_initialized=false` 时惰性执行 `smb_hw_init()`，失败记录日志并保持未初始化，避免运行时通过 sysfs 打开 `enable` 后绕过硬保护配置；
  4. `tb371fc_smb1396_remove()` / `shutdown` 仅在 `hw_initialized=true` 时执行带重试的停泵确认，禁用启动且从未初始化过时不访问 SMB1396。

## 隔离验证
1. **overlay 构建**：`pps_skip_build_iso.sh` 在独立 overlay `pps-skip-iso-1216` 中 `patch --forward --fuzz=0` dry-run + apply 通过；clang r596125、`ARCH=arm64 LLVM=1`、`KCFLAGS="-Werror"` 编译 `pps/tb371fc_smb1396_pps.ko` 成功（日志 `build-pps-skip-iso.log`，仅原有 pahole 版本提示，无代码 warning/error）。
   - 候选源：`tb371fc_smb1396_pps.c.candidate` SHA256 `3b8bdea0beb71b3d3c267ced232dae4705c6ed7d6d445917e706965c34a2ce20`
   - 候选模块：`tb371fc_smb1396_pps.ko.candidate` SHA256 `fd4caaf6a655e6edd07a52acafc58e7362c15df4fb2dad308569ce274d22a831`（419,712 B）
   - 原干净树 `oot/pps/tb371fc_smb1396_pps.c` / `.ko` 哈希保持不变（`0728b018...` / `736996e9...`，脚本输出 `UNCHANGED=yes`）。
2. **主机夹具测试**：复用 `PPS-Feedback01` 的 `fixture.h`/`io.h` 与 18 项状态机测试，增加 `smb_hw_init` 调用计数与 3 个断言：禁用轮询不调用 `smb_hw_init`/不读不写；启用惰性初始化调用一次；再次禁用仍不调用。`-Wall -Werror -fsanitize=undefined` 编译运行结果：
   - `original=0 high current feedback=6500 command_delta=-40`
   - `PASS 21 cases (incl disabled no-write/lazy-init); offline only`
   - 记录：`host-test.log`。

## 边界
- 本补丁为隔离候选，未应用、未打包、未刷入、未上机；仍需与 `PPS-Feedback01` 一起经过后续专项复核与受控实机验证，当前设备保持 `enable=0`。本轮没有设备访问或硬件写入。
