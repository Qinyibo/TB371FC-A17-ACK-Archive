# TB371FC · A17 人脸解锁接入边界

SS03 + UG01 已启动。当前实机有指纹服务。前摄 HI1339 为 Camera ID 1，朝向 270 度，支持 YUV 640×480、1280×720 等输出。两颗摄像头在核对时均关闭。未采集人脸或更改锁屏凭据。未注册 IFace，不能计为人脸可用。

协作者提交 c88b8856f 只记录 LineageOS 23 的 SenseProvider、co.aospa.sense 和 libmegface.so。三次解锁说明前摄在那套系统上可用。不能据此认定身份验证等级、授权分发范围或 Android 17 兼容性。

已用平板 Settings.apk（SHA-256 e27efa0231dff7ccd9e3fad8052d756f2a36c5b07e6c978a4a85b25e1386ee65）离线核验。以现有 TB371FCSettings 资源覆盖为基础，测试映射指向原录入页自身。idmap2 在 public 与 vendor 策略下成功将 0x7f140a02 映射至 config_face_enroll。没有安装测试 APK。证据见 static.txt、check.log、lookup.txt。

后续实现应保持单前摄由一个接口控制。
- AOSP 源码 hardware/interfaces/biometrics/face/aidl/android/hardware/biometrics/face/SensorProps.aidl 对单前摄要求 halControlsPreview=true。Settings 的 FaceEnrollPreviewFragment 会打开前摄，FaceEnrollSidecar 调用 FaceUpdater 的默认重载传入空 Surface。不要同时再由另一进程打开该传感器。
- 在 packages/apps/Settings/src/com/android/settings/biometrics/face/FaceEnrollEducation.java 的 config_face_enroll 入口接入受信任录入页，通过 Android 的身份验证与录入流程提供 Surface。FaceEnrollClient 的 enrollWithOptions 路径能转交该 Surface。IFaceService.enroll 要求平台签名级 MANAGE_BIOMETRIC，普通 Vendor 应用无法解决。尚未验证新页面的权限、跨进程预览或端到端录入。
- 在可复现且允许再分发的引擎、模板保护、用户隔离、隐私开关和真人验收就绪前，不发布人脸特性、不替换指纹、不用 AOSP 虚拟人脸 HAL 顶替。
