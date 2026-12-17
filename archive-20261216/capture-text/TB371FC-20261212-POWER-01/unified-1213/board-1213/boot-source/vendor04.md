# TB371FC 高通 GPT 后端

A17 的 AIDL 服务在 `device/lenovo/tb371fc/bootctrl`。这里用 Soong 将高通 GPT / UFS 后端从源码静态链接到该服务。构建此服务不需要原机分区镜像、旧的 libboot_control_qti.so 或 librecovery_updater.so。

## 首次准备

从 AOSP 根目录运行。使用 Linux 的 LF 检出，先放好本项目的 device 与 vendor 两个目录，并按板级 power/INTEGRATION.md 准备 Power 依赖。CAF_CHECKOUT 指向独立的上游 Git 仓库，放在 AOSP 树外。已有对应提交可省去 clone。

```bash
set -eo pipefail
git clone --branch lineage-23.2-caf --single-branch \
  https://github.com/LineageOS/android_hardware_qcom_bootctrl.git "$CAF_CHECKOUT"
board_vendor=vendor/lenovo/tb371fc
bash "$board_vendor/import-bootctrl.sh" "$CAF_CHECKOUT"
```

导入器只读取提交 `846dfb0652cc142e1783cbe085783527bbe4a190` 的 6 份源码和 NOTICE。应用固定版本的板级差异后，七项 SHA-256 必须全部匹配。保留上游 BSD 声明。导入拒绝覆盖已有 caf 目录。后续构建只需核验已有输入。

```bash
(cd "$board_vendor/caf" && sha256sum -c ../caf.sha256)
export OUT_DIR=out
source build/envsetup.sh
lunch tb371fc trunk_staging userdebug
m -j4 android.hardware.boot-service.tb371fc
target=out/target/product/tb371fc/vendor/bin/hw/android.hardware.boot-service.tb371fc
python3 -B "$board_vendor/verify-backend.py" "$target"
```

仅在同一产品、工具链、构建图及依赖定义不变时，修改已有 C++ 文件可直接增量构建。更改 Android.bp、产品定义、新增输入或切换产品后重新用 m 生成构建图。

```bash
prebuilts/build-tools/linux-x86/bin/ninja -j4 -f out/combined-tb371fc.ninja "$target"
python3 -B "$board_vendor/verify-backend.py" "$target"
```

## 检查范围

校验器要求 AArch64 动态可执行文件、PT_LOAD 至少 16 KiB 对齐、无上述两份旧库与 HIDL Boot 动态依赖。另核对编译后两张有序分区名表。固定记录宽度 72 字节。以下为已核准 C208 参考文件的 SHA-256、文件偏移及条目数，复核时须先对整库哈希。

- libboot_control_qti.so `017c26d0b43476e9391c9a756644243c133cbb2961192569791d46de0d12924f`，0x8842，39 条。
- librecovery_updater.so `d27c126c6fe62216abbef8623f7090e77179061dc9afaeeb1c47d6fb547e6b8d`，0x62fb，33 条。

未适配的上游表在本机还会匹配 featenabler、recovery、uefisecapp 和 vbmeta_system 四组分区。移植到别的设备必须重新核对。表匹配不能证明写入语义、OTA、掉电恢复或运行时行为。旧 C208 提取清单保留用于历史核验，禁止随包分发未授权文件。
