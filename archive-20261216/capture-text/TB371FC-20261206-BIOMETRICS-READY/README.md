# TB371FC 生物识别（指纹 + 人脸）上机测试预备包

**状态：`OFFLINE_ONLY / NO_DEVICE_TEST`。所有模块、DTBO 与测试程序均已在主机侧编译与符号/叠加校验通过，待平板充完电连接 USB 后按顺序实机测试。**

## 目录内容

- `modules/tb371fc_goodix_wiring_diag.ko`：接线与电源域诊断模块（27 符号、`144 Hz` `Module.symvers` CRC `missing=0, crc_mismatch=0`）
- `modules/tb371fc_goodix_fp.ko`：从原厂 4.19 完整移植并修复双电源/误释放缺陷的 ACK `6.18.65` Goodix GF3626 驱动（57 符号、`144 Hz` `Module.symvers` CRC `missing=0, crc_mismatch=0`，含 `dry_run` 参数与完整 `/dev/goodix_fp` + `NETLINK_TEST=25` ABI）
- `modules/tb371fc_qseecom_probe.ko`：只读 QSEE/TZ App ID 探测模块（5 符号、`144 Hz` `Module.symvers` CRC `missing=0, crc_mismatch=0`，调用 `qcom_scm_qseecom_app_get_id`）
- `dtbo/goodix-wiring-diag.dtbo` & `dtbo/merged-wiring-diag.dtb`：opt-in 接线诊断 DTBO 及已合入 `unified-board.dtb` + `ordinary-boot.dtbo` 的测试 DTB（启用 `vreg_l11c_3p3` (`3.104–3.304V`, `vdd-l7-l11-supply = <&vreg_bob>`) + GPIO23 IRQ + GPIO85 RST）
- `dtbo/goodix-fp-bench.dtbo` & `dtbo/merged-goodix-fp.dtb`：opt-in 完整 `goodix_fp` 驱动测试 DTBO 与已合入测试 DTB
- `bench-boots/boot-goodix-wiring-bench.img` & `bench-boots/boot-goodix-fp-bench.img`：已注入对应 `merged-*.dtb` + 144 Hz 内核与 ramdisk 的 `100,663,296` B 独立可刷/可临时引导测试包（已验证被 `dtbo_a` entry-2 二次叠加幂等无冲突）
- `bin/goodix_fp_bench`：静态编译 arm64 `/dev/goodix_fp` + `GF_IOC_*` + Netlink 中断事件闭环测试工具
- `scripts/01_live_readonly.sh`：无改动只读巡检（检查电源域、GPIO、`/dev/qseecom` / `/vendor/firmware_mnt/image/goodix*`、特征开关与相机服务）
- `scripts/02_bench_goodix_wiring.sh`：加载 `tb371fc_goodix_wiring_diag.ko enable=1` 验证 L11C 稳压器与 GPIO23/GPIO85 电气/IRQ 通路
- `scripts/03_bench_goodix_fp.sh`：分 `dry` / `live` 两阶段加载 `tb371fc_goodix_fp.ko` 并执行 `goodix_fp_bench` 捕捉手触中断
- `scripts/04_probe_face_frontcam.sh`：只读核查 `zz_tb371fc_unavailable_front.xml`、`HI1339` 节点与 Android `FaceAuth` 缺失层
- `scripts/05_probe_qseecom_ta.sh`：加载 `tb371fc_qseecom_probe.ko` 只读探测 `goodixfp`/`keymaster`/`gatekeeper` 是否已被 QSEE 预加载
- `QSEECOM-AND-FACE-AUDIT.md`：指纹 Layer 1/2/3 与人脸 Layer 1/2/3 详细边界审计
- `src/`：全部驱动源码与 `goodix_fp_bench.c`
- `SHA256SUMS`：全文件校验清单

## 建议上机执行顺序（待平板充电完成后）

```powershell
# 0. 验证离线包完整性（主机 WSL）
wsl.exe -d Ubuntu-24.04 -- bash -lc "cd /mnt/d/capture/TB371FC-20261206-BIOMETRICS-READY && sha256sum -c SHA256SUMS"

# 1. 平板在已进入 Android 的状态下，先推送预备包并跑只读巡检（无需重启/不触碰 DTBO）
adb push D:\capture\TB371FC-20261206-BIOMETRICS-READY /data/local/tmp/tb371fc-bio
adb shell sh /data/local/tmp/tb371fc-bio/scripts/01_live_readonly.sh
adb shell sh /data/local/tmp/tb371fc-bio/scripts/04_probe_face_frontcam.sh

# 2. 用带 dtbo/merged-wiring-diag.dtb 或 dtbo/merged-goodix-fp.dtb 的测试启动包上机验证：
adb shell sh /data/local/tmp/tb371fc-bio/scripts/02_bench_goodix_wiring.sh
adb shell sh /data/local/tmp/tb371fc-bio/scripts/03_bench_goodix_fp.sh dry
adb shell sh /data/local/tmp/tb371fc-bio/scripts/03_bench_goodix_fp.sh live
```
