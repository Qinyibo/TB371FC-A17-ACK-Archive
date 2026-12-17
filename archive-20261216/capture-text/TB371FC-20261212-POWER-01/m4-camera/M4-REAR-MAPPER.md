# [[TB371FC-M4-REPORT]] S5K4H7 与 A17 GraphicBufferMapper

2026-12-13，新增 cab8b2184。承接 09ebb72d5、70d7f4f90、26be4d319、74eef4b2e。当前分支 exp/a17-qpr2-batch3。相对 4efdae82e 合计 17 个文件，+1346 -3。git diff --check 通过，工作区干净。仅本地提交。

## 产物与验证

- camera/rear/Android.bp 将真实 CAMSS、转换器和 Mapper 编为静态库。AOSP 17 hardware/google/camera dee6c6743d086aa9b660b053b4f19dd6e45e083c 的 CameraDeviceSession::ImportBufferHandleLocked 在 google_camera_hal/camera_device_session.cc:986 用 GraphicBufferMapper::importBufferNoValidate。测试沿用该 API，生产函数只借用已导入的句柄，所有权仍属相机会话。单层 816×612 YCbCr_420_888，按实际 stride 写入，释放 fence 交还调用方。Mapper 不依赖私有句柄布局。
- 诊断二进制 installable: false，无 PRODUCT_PACKAGES。替换上一版用平板 libnativewindow.so 作链接输入的脚本，现在整个目标从 A17 图编出。没有全局库替换、服务注入、旧 HIDL 补库、空 HAL 或框架改动。
- 同一 C208 在 tmpfs 独立运行两次，各 3 轮 × 30 帧，mapper01.log 和 mapper03.log 均为 REAR_MAPPER_IMAGE_READER_PASS。每轮 lastSeq=29、descriptors=7，缓冲区 ID 和传感器时间戳逐帧匹配，消费者的亮度和两色度平面逐一比对同一 RAW 的紧密排列转换结果。未存图。此测试在单进程内，未覆盖跨 Binder、真正 Camera2 请求、未就绪的异步 fence、颜色/朝向、3A 或录制。

## 构建记录

- tb371fc / trunk_staging / userdebug，独立 WSL 挂载命名空间，设备树取 /var/tmp/tb371fc-power-1212a/m6-config/camss/board/camera/rear，与提交源码逐件 cmp 相同。A17 上游和隔离图背景见 ../m6-config/M6-SOURCES.md，relative 临时映射为 out。不代表整个系统冷编。
- ../m6-config/reader-soong01.log 已生成构建图，末尾的 unknown target 源于不可安装的测试没有同名 phony。用 build-reader.sh 指定生成的真实文件目标，避免再跑全量解析。../m6-config/reader-ninja01.log 2760/2760，重新编译四个翻译单元 reader-ninja02.log 152/152，正式脚本 reader-ninja03.log 150/150。临时 8 GiB 交换文件已经 swapoff 并删除，只留原 /dev/sdc 32 GiB。勿同时启动两份构建。
- mapper01.sha256 三次一致。libtb371fc_camss_rear.a 382990 B，0a87681d7380cc33f3e0c05dd7d010e6c5db31e55c7e4fdbc554a39d906ad22d。tb371fc_camss_reader_test 51904 B，6f49dd4d9eb7fef2392c9cae0c6e2c0fb8e2af57af45336be4baf99ce075ae5e。前一份 M4-REAR-READER.md 记录的 reader03 属于 74eef4b2e，仅供历史对照。

## 现场和下一步

- 没有新镜像或分区写入。原 Venus01 boot a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240 和 C208 vendor 2b031db477c4e237a86e7bcb49205fbae23bcf1e48ab588729c41011a0ee9d80。后摄 272 MHz 修正只在内存，重启会丢失。旧 sensor 在卸载时曾触发时钟警告，不要重复热卸载，详见 M4-REAR-YUV.md。
- ../m6-config/c208-mapper03.log 第 9124.72 秒，TB371FC-UNIT-A，_a，boot_id e6685a1e-6bb1-4990-ba84-d12f71deb861，boot_completed=1，system_server 918、cpustatsd 715、Power 594。47%、3890 mV、Charging，CAMSS 与后摄 suspended，Permissive。唯一 restarting 为 vendor.camera-provider-2-4，旧库错误累计 1820 次。Number of camera devices: 0。M5 不通过。
- 接入 A17 AIDL V4 内置相机，需要真实 HWL 的 provider、设备、元数据、请求和回调。先做可实测的单流处理，禁止虚报自动控制或注册空服务。待具备实际 HAL 后，成对替换旧入口并验证 vendor namespace、策略、冷启和应用。保留旧服务失败证据，不能按日志清零冒充修复。
本地提交 cab8b2184363518b38a7f326bca8eb18549c2889
