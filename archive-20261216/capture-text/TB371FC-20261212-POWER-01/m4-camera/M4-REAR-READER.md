# M4 后摄 · Android ImageReader 真实队列

TB371FC-UNIT-A，A 槽，e6685a1e-6bb1-4990-ba84-d12f71deb861。当前仍为 Venus01 / C208，未写入分区，像素时钟修正只在 RAM，禁止热卸载，详见 M4-REAR-YUV.md。第 6610 秒 boot_completed=1，system_server 918，电量 44%，两设备 suspended。系统相机仍为 0 台。

- 74eef4b2e 的 ReaderTest.cpp 直接生产后摄画面给本进程 NDK AImageReader，核对硬件缓冲区 ID、时间戳、完整裁切以及每一平面有效像素摘要。reader03.log 为 3×30 连续 816×612 帧，row=896，step=1/2/2，描述符稳定 7 个，REAR_IMAGE_READER_PASS。未存图。两次独立构建 reader03 的 SHA-256 同为 0184523ae4e76444c78cd62a1f4aa0ac2d7183fbf377c6e26b7d3db73f7c0bcd。诊断链接输入仅本机 system 的 libnativewindow.so，未分发。
- 排除误判。reader01.log 的 -16 是临时构建目录中残留旧 Rear.h，少 sensor_，导致 C++ 类布局不一致。reader-trace-raw01.log 仅见 Binder ioctl，无媒体 ioctl。connect01.log 证实 new/getWindow/connect/setUsage/disconnect 全 0。A17 frameworks/native 593e3052380a5890d9c5fcefcda1e7275f6a2c01 的 BufferQueueProducer.cpp 1446-1454 打印 1024 提示后会继续 connectCommonLocked。无需改动 bigger_imagereader。所有翻译单元必须从同一个 camera/rear 目录编译。
- a17-camera-closure01.log 按 C208 实体库、a17-hals、设备 linkerconfig 对照 AOSP 17 libgooglecamerahalservice.so。15 件本机缺少，22 件同名不同字节，2 件一致，8 件是系统共享接口。probe-abi01.log 在单进程临时目录用 37 件新构建库验证 dlopen(RTLD_NOW) 与 CameraServiceMain 符号解析，通过后已清理。没有调用该入口。验证在 shell 上下文，不能证明 vendor 服务命名空间、SELinux 或 VINTF 通过，差异 22 件不等于需要替换 22 件。
- 下一步用真实请求缓冲接 HWL。不要把队列测试作为服务安装，不可引入空 provider、全局共享库覆盖、进程注入或旧 HIDL 补库。旧服务崩溃尚在，Camera2、AF、曝光、颜色与画面朝向仍待验证。
本地提交 74eef4b2ec295f5e4a0a0eb49b26a9ac72929a91
