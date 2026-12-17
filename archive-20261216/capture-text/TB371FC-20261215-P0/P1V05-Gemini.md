# TB371FC · P1V05 · HEVC 编码和 Venus 恢复

本地 a009abc75db928d6ee8ffff3a72e8663dcd14850 只更新重载所需的 11 个 Venus 固件安装规则及说明，未刷新 Vendor。原机 SS03 + UG01，运行态仍缺这 11 个文件。目录 D:/capture/TB371FC-20261215-P0/P1V05/，WSL /mnt/aosp17/tb371fc-p0-clock-1215/venus-encode-01/。

- list.c2.log 显示 Android 默认 AVC 为硬编，当前 HEVC 仅软件。原生 /dev/video1 直接编码 Main 8 位，1920×1080 和 3840×2160 各 30 帧，逐帧 PTS、EOS、FFmpeg 和平板硬解像素哈希 60/60。GOP=0 被拒，同会话设置 6 项控件后 6/6 读回，两段编码重复哈希一致。均为合成片，不等于长稳或 App 通过。
- 在原 69d668bd4 的 a17-v4l2.patch 后重放 source/hevc-main.patch（21a5b5fb05fa7fb29de24722a329d982cbc432d3a1240fc37a32ade0e3ca4e68），原库与实机哈希对齐，独立增量编译。仅临时测试进程加载两个候选库，无 AIDL 服务注册或系统库替换。调查发现私有测试环境的 Binder、mapper 选择错误及旧 HIDL 输入管理器析构问题。候选删除 HIDL 调用，现有构建图仍带 HIDL 动态依赖，后续统一更新 Soong 时再核。store-04.log 实例正常关闭。stream-01 最后带 EOS 的帧被误忽略，修后 stream-02 两尺寸各 12 帧，VPS/SPS/PPS、内容和 PTS 24/24 通过。
- 首次切回硬解时 Venus 报 firmware fatal，见 venus-reset.log。固件重载因 qcom/tb371fc/venus.mdt 缺失失败，临时提供同机签名原件后 9710.320231 recovered。采集进程在打印结果后超时 124。已撤销临时搜索项并核验 /vendor/firmware，无临时设备文件遗留。基准硬解 30/30 和上述 24 帧硬解均在恢复后通过，系统组件 PID 559 未变。不能把恢复失败当作首次 fatal 的原因。
- 自检以第一阶段固件清单为单一来源，扩大原生 PRODUCT_COPY_FILES 输入，旧 98 项无差异，未添加启动脚本。缺 mdt 与 b09 两个负例均被拒绝。新镜像未上机，先验收 Vendor 重载路径，再做编码转解码回归。在定位首次 fatal、整机应用通路和 AVC 回归前不发布 HEVC 编码，不宣称 Main10 编码或屏幕 HDR。
