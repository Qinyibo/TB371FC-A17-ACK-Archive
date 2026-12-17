[[TB371FC-M1-REPORT]] PM8150B 静态枚举与 ADC 实测
沿用 ed78d5740 的 boot，参考 401970773 的 ADC 通道声明和原板级 Type-C 策略，移除 tb371fc_pmic2_pd.ko 和 modules.load 中唯一入口。内核和 vendor 未动。静态节点的原有属性和动态模块逐项相等。boot-static01.img 64,135,168 B，精确回读 SHA-256 7211dae63149ade9271575734043c5f294eb93188b48d006f6f3d16d3b6d7191。146 模块 8533 项 0 错，vendor 与上层标签检查通过。
4e0821cb-3921-4e2d-85fb-44cdc5050e89，A 成功，已开机解锁，早挂载 7 ms。电脑 USB default、UFP、tcpM 8 个标签在位。ADC5 通道 8 的 VBUS 4934944 uV，熄屏 MM8013 29% 3817 mV -285 mA。未接外部 PD 头，泵离线且仅 RAM 关闭。通道 7 是电压，不能充当输入电流。与上一包一样，启动中有两次 TCPM hard reset 消息，后续需复核。
首扫未命中保存的 AP，唤醒并重扫后自动取得 IPv4，域名 ping 2/2。传感器 41、蓝牙 ON、温控 Ready、traced 与 cpustatsd running。21 个重启服务待治理，未切 enforcing。
本地提交 10affaecaec5c60b2f4702df877b409ad918c841
