# TB371FC A17 后摄单流请求队列

2026-12-13。继 M4-REAR-MAPPER.md。仅本地，6 文件 +652 −5。git diff --check 通过。无分区写入。C208 与 272 MHz 内存修正条件不变。不可重复热卸载。

接入 Google HWL 真实请求与回调类型，单路 816×612 YUV，手动曝光。A17 既有 Ninja 编译和链接参数复用，独立编译 RequestTest.cpp、RearPipeline.cpp 和三份转换/传感器源码，尚未为此队列重新生成 Soong 图。诊断件 SHA-256 946822dfb7bda5e0a3130d08380757a616aa52ccb2c5a9a2f3c7abe609619343。hwl04.log 记录同一台 C208，3 轮每轮 48 个真实结果和 4 个主动取消，三次 fds=7，REAR_HWL_REQUEST_PASS。包含回调重入补充请求、重复缓冲拒绝、已就绪的 DMA-BUF fence 切换，未覆盖未就绪 fence。快门时间按 VFE 完成减行偏移和曝光估算，禁止宣称硬件 SOF 或 REALTIME。未存图。框架仍为 0 个设备，HIDL 入口仍重启。故障反馈前最后一次观测 uptime 10221 秒，电量 48%。

A16 参考 ca4cab3e7 的文档 69，包括双摄切换、S5K4H7、GT9772、HI1339。f0db6419d 修复镜头控制关闭生命周期。d235ee6db 后摄色卡仅单一光源，43a1a2b0c 前摄独立。不要迁入 LD_PRELOAD、旧 HIDL 或 RGB 调试属性。下一步接 A17 原生 provider / session 和真实枚举，按板级硬件记录复用，不能把队列测试计为 Camera2 通过。
本地提交 6fca95e40b36ad38600b28bc450a369b49b321c8
