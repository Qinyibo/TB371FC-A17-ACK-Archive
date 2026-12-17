# 11 · 单前摄人脸解锁，AOSP 17 原生接入的可行性边界

请作为独立工程师交叉核查，仅使用本文件中的现场材料与可查证的公开上游资料。机型是联想小新 Pad Pro 12.7 2023，TB371FC / spinel，骁龙 870（SM8250-AC），AOSP 17 QPR2，ACK 6.18.65，机内 UFS 直启。截至 2026-12-15，在机组合 WR01 boot + UG01 vendor。WR01 相对 SS03 的启动包只变更 ath11k.ko。文中早期测量只代表各自版本。文件可独立阅读，你没有本机、固件或私有仓库访问权。

目标是原生、稳定、可复现、方便社区移植。只做分析，禁止操作设备、改分区或索取凭据。不要引入常驻看门脚本、固定延时、隐性回退、吞错、全局替换库、虚假能力声明、降低安全或热保护。不要建议重新开发已验通的部分。

## 只做架构和可行性核查

只有一颗前置 RGB 摄像头。希望保留现有凭据、指纹能力和隐私边界，评估是否存在可维护、可复刻、允许向社区发布的人脸解锁路线。没有授权采集或录入人脸，不要提供绕过身份验证、强度冒充或修改凭据的做法。若不满足条件，应明确暂停在哪一步。

## 当前证据

- 机主已经确认 Goodix 指纹可用。保留原有指纹 AIDL、Gatekeeper、QSEE 和模板。不换验证链。
- 本机前置 HI1339，Camera ID 1，朝向 270 度，已有 640×480 与 1280×720 YUV 输出能力。双摄已有预览和 JPEG 记录。当前没有注册可用的 IFace 服务。不能把相机可用换算成人脸认证可用。
- Android 16 / LineageOS 23 协作者 c88b8856f 有 SenseProvider、co.aospa.sense、libmegface.so 方案及三次解锁记录。仅可证明该历史组合有运行记录。授权分发、接口版本、模型来源、认证强度和 Android 17 适配尚未核实。禁止直接继承旧桥或闭源库。
- 当前 A17 的 Settings.apk 曾用 idmap2 离线核验 config_face_enroll，public 与 vendor 策略下测试映射成功，指向原录入页自身。未安装测试 APK。未采集生物信息。该映射没有提供算法、身份校验或模板存储。
- 限制为当前不改写 system_a，不改上游 framework，不新增未授权专有输入，不虚报系统 feature、认证强度或成功回调。

**AOSP hardware/interfaces/biometrics/face/aidl/.../SensorProps.aidl**

```java
   37      /**
   38       * Whether or not the HAL is responsible for showing the face enrollment preview to the user.
   39       * Devices with multiple front camera sensors can set this to false and rely on the framework to
   40       * show the preview with one of the unused cameras. Devices with a single front sensor must set
   41       * this to true and configure their send their camera stream to the preview surface provided by
   42       * the framework.
   43       */
   44      boolean halControlsPreview;
```

**AOSP Settings FaceEnrollEducation.java**

```java
  360          final String flattenedString = getString(R.string.config_face_enroll);
  361          if (!TextUtils.isEmpty(flattenedString)) {
  362              ComponentName componentName = ComponentName.unflattenFromString(flattenedString);
  363              intent.setComponent(componentName);
  364          } else {
  365              intent.setClass(this, FaceEnrollEnrolling.class);
  366          }
  367          WizardManagerHelper.copyWizardManagerExtras(getIntent(), intent);
  368          if (mResultIntent != null) {
```

## 希望你回答

1. 单前摄场景下，谁管理预览 Surface 与相机生命周期？如何避免 Settings 与 HAL 同时抢占前摄？请按目标 Android 版本核对接口契约，哪些需要签名组件、SELinux 权限或系统侧支持？
2. 将可预览、可调用模型、可录入、可认证、可安全发布五层分开。每层列最小前提与否决条件，覆盖用户隔离、模板保护、隐私开关、撤销、锁定、重启首次解锁和现有指纹回归。不要假设普通 RGB 引擎天然满足任何认证等级。
3. 检索许可明确、可独立复刻的开源实现时，代码许可和模型权重许可分别查。若没有合适来源或本阶段不能落地，请直接说缺什么，避免做假 HAL 或只点亮设置入口。建议只读验证清单，禁止真人采集、调用摄像头或更改任何安全设置。

## 请按这个格式交付

开头给一句裁定。接着只列两个最有区分力的假设、各自的关键反证。选下一轮唯一首选实验，写清不变量、要采的字段、时钟、通过和失败条件、如何还原。给最小原生改动位置及不应修改的层。资料请链接到明确版本的上游代码或提交，前提不符时说明。缺证直接标明，区分推测、代码事实与实机事实。控制在一页以内，避免泛泛排查清单。
