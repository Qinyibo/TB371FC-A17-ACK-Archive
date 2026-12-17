# static01 同轮服务核查

4e0821cb-3921-4e2d-85fb-44cdc5050e89。308 秒快照 21 个 restarting，随后日志每项 39–58 次退出。services.tsv 对应进程和 RC，abi.tsv 记录 ELF、哈希和退出情况，owners.tsv 对照物理层与上层，consumers.tsv 是引用字符串命中，不等同活跃消费者。21 个实机 ELF 与物理 vendor 全部逐字节一致。13 次启动链接缺口，另有 QTEE impl 的 dlopen 错误。除标记 32 的四项外均为 ARM64。链接器实际 namespace 见原文，未报告的不能推断。

|服务|证据与消费者|归属|
|---|---|---|
|vendor.per_mgr / vendor.per_proxy|旧 PM 双端，system information / device configuration 失败，上下层同文件双定义，旧固件方式不能控制主线 remoteproc|M2 删服务、触发器和旧入口，保留 pd-mapper|
|wfdvndservice / wifidisplayhalservice (32)|libavservices_minijail 缺 libminijail，旧 Wi-Fi Display，不属于 Wi-Fi STA|M2 按既有清单退役，DP 外设独立验|
|perf-hal-2-2|libxml2 缺 libandroidicu，旧 libqti-perfd 消费者与属性|M2 清入口和属性，M3 原生 Power|
|qteeconnector-hal-1-0|impl 间接缺 libandroidicu，libGPQTEEC_vendor 和 libQTEEConnector_vendor 引用|M2 按裁定清服务，保留必要依赖给 M4 复核|
|hwdiag (32)|diag open 111，旧诊断|M2 去入口|
|vendor.qrtr-ns|status 1，未见直接错误。ACK net/qrtr 内置名称服务，qrtr_smd/mhi 已加载。未证明退出原因|M2 去重前确认内核符号与现有客户端|
|display-color-hal-1-0|1.5::IDisplayColor 未声明，Mesa 实际显示路径不依赖该服务|M2 清下游服务，保留活跃渲染库|
|hqkitservice|IHQKitService 注册失败但 exit 0 仍重启，libhqkitservicehelper 命中|M2 查调用方后去旧入口|
|feature_enabler_client|PFM trusted app open 失败|M4 核依赖，禁接入旧安全桥|
|qcomsysd|libxml2 缺 libandroidicu，persist.vendor.qcomsysd.enabled=1 启用|M2 查独立客户端，连同两条属性触发一起处理|
|dms-hal-2-0|libxml2 同错，Dolby 有旧 effects 引用，当前 A17 audio APEX 独立|M2 联查音效配置，保住 4 扬声器录音|
|neuralnetworks_hal_service|缺 neuralnetworks@1.0，高通旧 HIDL|M2 核 manifest 与客户端，后续独立加速器专项|
|vendor.capabilityconfigstore|libxml2 同错，fstman 等引用|M2 跟消费者核对，禁补全局库|
|vendor.cas-hal-1-2 (32)|缺 cas@1.1，独立媒体条件访问|M4 媒体依赖核查|
|vendor.drm-widevine-hal-1-3|libwvhidl 缺 CBS_init|M4 受保护播放专项，不改全局 libcrypto|
|vendor.limits-hal|缺 thermal@2.0。物理 vendor 命中仅服务、RC、接口库。A17 AIDL 和 thermal-engine 均 running|M2 可清旧 HAL，保留 thermal-engine 和内核保护|
|vndservicemanager|BpBinder::handle 缺符号，实机 pid 1251 qccvndhal 同时打开 vndbinder/hwbinder|M2 单独复查实际消费者，不能单删管理器|
|tb371fc_qseecomd|上层同名服务与物理 vendor.tb371fc_qseecomd 共用 qseecomd，缺 libandroidicu。指纹进程 running 不代表可用|M2 不迁上层入口，M4 Goodix|
|vendor.camera-provider-2-4|缺 camera.provider@2.4。旧 boot-media 脚本另有临时 bind，未证明相机可用|M4 相机，不迁 bind|

保留以上原始材料。未通过删除声明或停止服务制造绿色结果。本次供电寄存器只读 2631:00、2641:08，分别 bit0 与 bit6 均清零。USB 电脑口未经历 PPS 运行后停泵。