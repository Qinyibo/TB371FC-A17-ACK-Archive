# TB371FC LineageOS 23 移植

- [SSH 构建环境、源码和输入归档](../../handoff/2026-11-28-sync-audit.md)
- [真机进度与复测记录](../../handoff/2026-11-28-los23-native.md)
- [4.19 vendor B 的策略合编记录](../../handoff/2026-11-28-los23-vendor-b-policy.md)
- [第 022、023 轮内核配置](../../configs/los23/)
- [真机刷写、启动摘录和输入校验值](../../evidence/los23/)

`firststage/` 保存 Android 16 首阶段探针与构建脚本。`native/` 保存 test-008 的恢复镜像打包脚本、fstab、initramfs 启动流程、UFS 只读守护程序和稀疏镜像接收器。云端脚本保留当轮实验目录结构，使用已有的 Linux 6.18 源码及输出、R108 打包输入、天马 Adreno 载荷和 LOS/vendor 镜像。请按脚本中的输入路径准备这些依赖。镜像由构建机生成，输入和输出的哈希在 `evidence/los23/`。

本机真机脚本使用 Python 3.11+、pyserial 和 Android Platform-Tools。在本机通过 `TB371FC_DEVICE_SERIAL` 提供已核对的测试机序列号。可用 `TB371FC_FASTBOOT` 指定 Fastboot，`TB371FC_LOS_RUN` 指向含候选目录与 `candidate-test-006/transport-local/` 的本地目录。下面的命令复用已刷入的 test-008，日志写入独立的轮次目录。脚本会核对测试机身份、A 槽、分区容量和候选哈希。

```sh
TB371FC_DEVICE_SERIAL="$TEST_DEVICE_SERIAL" TB371FC_LOS_RUN=/path/to/local/run TB371FC_CANDIDATE=candidate-test-008 \
  python3 scripts/los23/host/test-native-los.py test-008-retry --reuse
```

`qemu/` 保存云端第 022 轮的配置脚本和镜像修改记录。QEMU 机型补丁 `tb371fc-qemu-virtio.patch` 基于 `efa5fff5a8d596cac0fe84f648cefeea25ae2f73`。Ranchu Mapper、软件 KeyMint 和相关策略用于云端模拟器。真机使用天马/Adreno 设备树及配套 vendor。
