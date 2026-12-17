# TB371FC A17 指纹隔离实验

只适用于 2026-12-12 M1 测试机。仅供现场复测，禁止接入 init 或产品构建。
实验不改分区、功能声明、SELinux、软件 Gatekeeper 或既有截图修复。

## 启动链

- 物理 vendor 中的 `etc/permissions/android.hardware.fingerprint.xml` 令 SystemServer 启动指纹服务。HIDL manifest 是 `etc/vintf/manifest/android.hardware.biometrics.fingerprint@2.1-service.xml`。
- `etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc` 声明 disabled 的 `vendor.fps_hal` 和 `tb371fc_qseecomd`。两者可被显式启动。不要混淆另一个服务 `vendor.tb371fc_qseecomd`。
- `etc/init/init.tb371fc.fingerprint.rc` 调用 `bin/tb371fc_fp_early.sh` 和 `bin/tb371fc_fp_bringup.sh`。前者被 init 拒绝执行，后者检查就绪标记。
- 生效的启动镜像还含 `etc/tb371fc-boot-media/start.sh` 的 `fp_gatekeeper()`。这里直接启动了 `tb371fc_qseecomd`，并在 HMAC 初始化失败后仍启动 `vendor.fps_hal`。只检查物理 vendor 会漏掉这个入口。

## 还原和后续

实验只向 init 发送两次 ctl.stop。正常重启会恢复原有启动链，包括其已知缺陷。重启前重新核实 ADB、MM8013、电压和 USB 稳定性。
量产方案需同步处理指纹声明和实际启动入口，拆除强制写就绪属性的旧逻辑。先定位 QSEECom 进程退出与 HMAC 初始化失败的原因，确认真实注册、录入及解锁后再启用。禁止依靠延时启动或屏蔽日志。
