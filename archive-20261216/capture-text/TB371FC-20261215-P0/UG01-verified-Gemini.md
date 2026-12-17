# UG01 实机补验

本地提交 55fce5af0c441738ab207a68c8643a51a5066ab0，源码 d51343f018e95bc835643899229c9dc4aa792ccf。Android USB 通知和设置入口已通过。Windows 先后枚举 MTP 4ee2、PTP 4ee6，最后回到 4ee7 仅调试。Windows 看到了内部存储和 SD 卡。未复制用户文件。证据在 D:/capture/TB371FC-20261215-P0/USB3/UG01/。SS02 的 PS5169 模式从 0x80 变为 0xd0，当前仍为 USB 2.0，候选内核还没有通过 SuperSpeed 验收。

人脸识别只读检查。A17 当前未注册系统 face 服务，生物认证只有指纹。前摄 Camera ID 1 正常枚举。协作者 c88b8856f 记录了 Android 16 LineageOS 23 使用 SenseProvider、co.aospa.sense 和 libmegface.so 的三次实际解锁。AOSP 17 本地参考实现为虚拟测试 HAL，不能作为真机认证。接下来先评估可分发的人脸识别引擎和 AIDL IFace 接入，不移植旧框架兼容桥。
