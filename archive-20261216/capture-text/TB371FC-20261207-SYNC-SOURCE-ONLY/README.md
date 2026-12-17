# TB371FC / Android 16 / ACK 6.18.65 · 12-07 整合源码候选

**SOURCE ONLY / DO NOT FLASH。不是 ROM，也不是可刷候选。**
保留本机整合父提交 7bc67bc，与协作父提交 75af1d0414cbd997dad014fae8e23c86d7aae076 的合并。原工作区和 GitHub 分支未改。

## 本批合入
- 协作四扬 + 主麦、USB-C 音频和蓝牙 A2DP 路由，保留本机四扬恢复脚本；新 HAL 未在本机听音。
- 保留本机后摄校色复算 CLI 与参考值，接入协作双摄、GT9772、相机灯和编码器选择；未重建同轮 camera.so。
- 协作持久化指纹 / Gatekeeper，PPS 关泵回读，DP 和 CTN730 源码与打包入口；不把设备枚举或协商值当成最终验收。
- 从两条媒体路线中保留 AIDL V4L2 Venus 为候选默认；需确认用户态组件与图形栈相容，不能静默改为软解。模拟 network provider 默认关闭。
- 反重力 e9d7367（三档/Pogo 等另一条实验线）作为参照，并非此 merge 的父提交；未直接叠它的旧镜像。

## 已跑离线
- 打包脚本 bash -n、配置检查、拒绝非法开关；后摄 24 色块复算匹配参考 WB/Q5；10 个指纹启动准备检查通过。
- 本机 WSL Module.symvers sha256: 237925758e7f8f5d1dc8b2d50cf67e7268cdac3a37a61d6e6bc6a12a47880ba8。
- 协作 PPS-stop 报告 74 的 Module.symvers: 2bcea7edfe205b153c34bdd76a4c8509745cee1708346933238d5f613dc0d519。不同哈希不能宣称全模块 ABI 相同。
- 完整打包预检未通过：缺干净目标板基线及匹配的最终内核输出/外置模块；预检路径另缺原厂 DTBO 模板、基线 initramfs、BusyBox、mkbootimg、匹配 Codec2 组件、Goodix/SG/HMAC。可重复利用本地旧材料前需逐个核对来源，不把旧包重命名成候选。

## 后续重建入口
Linux 构建：scripts/los23/native/pack-ack618-ufs-cloud.sh --check-config；备齐一致的 KERNEL_OUT、BOARD_DTB、RECOVERY_TEMPLATE、BASE_PAYLOAD、SYSROOT、MKBOOTIMG、VENDOR_TREE、CODEC2_ROOT/CODEC2_COMPONENTS、FP_SRC 以及 EXTRA_MODS_DIR 后，用 PREFLIGHT_ONLY=1 REQUIRE_VERIFIED_C2=1 先查输入。该预检只检查文件，不能代替 ABI、布局和合成结果校验。
只有同轮 boot/DTBO/vendor、必要的 system/super 和 SHA256SUMS 都完成，并比对 ABI、DTBO slot、EROFS 和回退后再提出上机。不要动恢复、bootloader 或安全固件分区，不清数据；刷写须另获授权。
