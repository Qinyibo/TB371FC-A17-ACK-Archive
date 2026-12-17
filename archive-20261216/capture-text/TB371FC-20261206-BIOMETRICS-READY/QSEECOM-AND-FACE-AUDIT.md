# TB371FC 指纹（Goodix GF3626）与人脸解锁离线审计报告

**范围与边界：`OFFLINE_ONLY / NO_DEVICE_TEST`。本文所有结论均基于本机已提取镜像、源码树与 ELF 符号审计，不包含真机运行态结论。**

---

## 一、指纹解锁（Goodix GF3626）分层就绪状态

### Layer 1：硬件电源 / GPIO / 6.18.65 内核驱动 / IOCTL / Netlink —— **已可上机实测**

1. **硬件接线与供电来源（已核对库存 DTBO #2 & #10 及上游 SM8250 参考板）**：
   - `goodix_fp` 原厂 DTBO (`port-dtbo.2.dts`)：`compatible = "goodix,fingerprint"`，`fp-gpio-irq` = **GPIO 23** (`0x17`)，`fp-gpio-reset` = **GPIO 85** (`0x55`)，`goodix_vdd-supply = <&pm8150a_l11>`。
   - `port-dtbo.10.dts` fragment@78：`qcom,init-voltage = <0x326a40>` (**3,304,000 uV**)。
   - 上游 ACK 6.18.65 (`drivers/regulator/qcom-rpmh-regulator.c:1035`) + 参考板 (`sm8250-xiaomi-pipa.dts` / `qrb5165-rb5.dts` / `sm8250-hdk.dts`)：PM8150L `ldo11` (`"ldo%s11"`, `&pmic5_pldo`) 父供电统一为 `vdd-l7-l11-supply = <&vreg_bob>`，电压范围 `3104000–3304000 uV`。
   - `unified-board.dtb` 无碰撞核查：`tlmm=0x4a`，`vreg_bob=0xe1`；`spi@990000`、`spi@99c000` 及占用 GPIO85 的 `pcie@1c10000` 均为 `status = "disabled"`；`regulators-1` 当前尚未定义 `vdd-l7-l11-supply` 与 `ldo11`。
2. **两套 Opt-In 独立 DTBO（均已通过 `fdtoverlay` + `unified-board.dtb` + `ordinary-boot.dtbo` 合入校验）**：
   - `dtbo/goodix-wiring-diag.dtbo` -> `dtbo/merged-wiring-diag.dtb`：验证 `vreg_l11c_3p3` (`0x11b`) 与 GPIO23/GPIO85 电气/IRQ/复位通断。
   - `dtbo/goodix-fp-bench.dtbo` -> `dtbo/merged-goodix-fp.dtb`：为 `tb371fc_goodix_fp.ko` 暴露完整 `goodix_fp` 与 `vreg_l11c_3p3`。
3. **两份同轮 144 Hz `Module.symvers` 对齐 `.ko`**：
   - `modules/tb371fc_goodix_wiring_diag.ko`（27 项导入符号，`missing=0, crc_mismatch=0`）
   - `modules/tb371fc_goodix_fp.ko`（57 项导入符号，`missing=0, crc_mismatch=0`）：
     * 从库存 4.19 (`gf_spi.h/.c`, `platform.c`, `netlink.c`) 完整移植至 ACK 6.18.65；
     * 完整保留用户态 ABI：`/dev/goodix_fp`、`GF_IOC_MAGIC 'g'` (`0..14`)、`NETLINK_TEST=25`、input 设备 `"goodix-fp"`，新增 `dry_run` 只读解析参数；
     * 修复原厂 4.19 的两个实锤 Bug：去掉 `gf_probe()` 重复的 `devm_regulator_get(dev, "vdd")`（统一 `goodix_vdd` + 可选 `"vdd"` 回退并请求 `3.104–3.304V`），以及修复 `platform.c` `err_irq:` 在 `rc==0` 成功路径上误释放 `reset_gpio` 的缺陷（改用 `devm_gpio_request_one`）。
4. **用户态 `/dev/goodix_fp` 静态工具 (`bin/goodix_fp_bench`)**：
   - 静态 arm64 ELF，支持打开 `/dev/goodix_fp`、注册 `NETLINK_TEST=25`、调用 `GF_IOC_INIT` / `ENABLE_POWER` / `RESET` / `ENABLE_IRQ` 并实时监听按压手指产生的 `GF_NET_EVENT_IRQ` 中断事件。

---

### Layer 2 & Layer 3：QSEECOM TEE 会话与 Android HIDL HAL 阻塞边界（**尚未打通，待上机定界后再接**）

1. **Vendor 侧 ELF 与 VINTF 现况**（审计自 `vendor-stage1-tree`）：
   - 存在 `bin/hw/android.hardware.biometrics.fingerprint@2.1-service`、`lib64/hw/fingerprint.default.so`、`lib64/libgoodixhwfingerprint.so`、`lib64/libgf_hal.so`、`lib64/libgf_ca.so`、`lib64/libQSEEComAPI.so`、`bin/qseecomd`。
   - 原生特征被 `etc/permissions/tb371fc-no-fingerprint.xml` 显式禁用（保持原样，**禁止在未打通前移除**）。
   - `prepare-soft-security-vendor.py` 在启用 AOSP SDK 36 软件 KeyMint 时已移除了 `qseecomd.rc` 与旧 `vendor.qti.hardware.qseecom@1.0-service.rc`。
2. **内核 & ION 硬缺口**（实证自 `libgf_ca.so` / `libQSEEComAPI.so` 字符串及 6.18 内核配置）：
   - `libgf_ca.so` 依赖 `gf_sec_ion_malloc`（`/dev/ion`）与 `QSEECom_start_app` / `QSEECom_send_modified_cmd`（`/dev/qseecom`）；
   - ACK `6.18.65` 启用的是 `CONFIG_QCOM_QSEECOM=y`（`drivers/firmware/qcom/qcom_qseecom.c`），仅支持内核态 `auxiliary_bus` 查询已加载 TA（默认列表仅 `qcom.tz.uefisecapp`），**既不提供 `/dev/qseecom` 字符设备，也不支持 `/dev/ion` 与 TZ ELF 加载 IOCTL**。
3. **上机后的下一步决策路线**：
   - 先用 `01_live_readonly.sh` 核实 `/vendor/firmware_mnt/image/goodix*` 是否真实存在、以及内核 `qcom_scm_qseecom_app_get_id` 能否查到已预加载的 `goodixfp` / `gf_*` TA；
   - 若 TEE 仅需用户态通信：后续可评估“内核 `qcom_scm` + `dma-buf`/QTEE SHM Bridge 最小 `/dev/qseecom` 字符设备适配 + `libion`->`dmabuf_heap` shim”（需先实机验证硬件中断与 TA 名称后单独开包）。

---

## 二、人脸解锁（2D RGB / `HI1339` / `IFace`）离线审计结论

1. **前置摄像头层（Layer 1）**：
   - 依据 `docs/PORTING/TB371FC-NATIVE-CAMERA-BRINGUP.md`：原厂双摄分别为后摄 `S5K4H7`/`GC08A3` 与前摄 `HI1339`（CCI1 / CSIPHY1 / reset GPIO92 / MCLK GPIO95）；当前 6.18 仅完成 `S5K4H7` 后摄 RAW10 与静态 `camera.qcom.so` 对接，**尚无经过实机验收的 `HI1339` 主线 6.18 驱动**。
   - `vendor-v10` 叠加层明确附带 `etc/permissions/zz_tb371fc_unavailable_front.xml`（`<unavailable-feature name="android.hardware.camera.front" />`），表明前摄尚未在 Android 注册可用。
2. **算法与 HAL / Framework 层（Layer 2 & Layer 3）**：
   - Stock vendor 中虽遗留了 `etc/face3d/qcnn_concat_file_model-0324_2_encrypted`（`9.46 MB`）、`lib64/libface3d_dev.so` 与 `lib64/libmmcamera_faceproc*.so`，但 `vendor-stage1-tree` **不存在**任何 `android.hardware.biometrics.face` AIDL/HIDL HAL 服务进程、VINTF 声明或 `faceunlock`/`faceauth` `init/*.rc`（`offline_audit.py` 实测 `face_declared: false`）。
   - Vanilla LineageOS 23 GSI 不内置专有 2D 人脸解锁服务（`FaceUnlock` APK / `IFace` AIDL Weak/Convenience Class 1 HAL 均需前摄 `Camera2` 稳定产出可用帧之后再行接入，且严禁在无真机前摄帧前提前声明 `android.hardware.biometrics.face` 特性）。
3. **结论**：当前人脸解锁处于 **“硬件前摄 + 开源 2D Camera2->IFace HAL 尚缺”** 阶段，已配备 `scripts/04_probe_face_frontcam.sh` 供上机一键定位前摄节点与权限阻塞，待先打通 `HI1339` 前摄成帧后再接入开源 Class 1 AIDL `IFace` 服务。
