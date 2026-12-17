# TB371FC · Link01 与 WiFi02 交接

本地 b2a28cd893a38b49b7ca7020e63b1e4135c88bc3，仅提交实测结果。当前实机仍是 SS03 实验 boot + UG01 vendor，未刷以下候选。D:/capture/TB371FC-20261215-P0/ 为以下相对路径的根目录。

- USB3/Link01/ 下 off-a、off-b、cmd-a、cmd-b 均通过双向 SHA-256，Windows UCX 与板端 EP1 OUT 完成字节相等。off-c 和 cmd-1g 卡住时，板端分别超过主机已完成量 8 × 16384、7 × 16384 B。两次均留有 8 个硬件持有的 OUT 请求，重新绑定恢复有线且进程不变。不能从 Sleep 单独断言 LPM 是根因。原始 ETW 与跟踪留本机。
- WiFi 未配 WoWLAN 时，s2idle 进入后出现本地 DEAUTH_LEAVING，恢复时 PNO 不支持。临时启用断开唤醒后 wow-b、wow-c 的 8.27、8.23 秒休眠保持原关联及 IPv4，仅 wow-b 的 USB 助手也完整通过。wow-d 的 12.89 秒保留原关联时间但控制命令断开。原值已全部恢复。未测 AP 真实消失后三轮找回。
- 仅在电脑端启用事件监听，配对目标上线验证无线 TLS。USB3/Link01/wireless_events.py 与 wireless.log 留本机。监听依赖当前 PC 会话、ADB 服务和已授权 WLAN。不开放 5555，不让平板常醒。
- WiFi02/vendor-wifi02.img，109772800 B，02cb6a326a0b848e41ebe0668e10c9b882ab291e57fe9dd707c4fc8aa3b5583c。只新增原生 supplicant 配置目录及文件，配套 WiFi02/WiFi02.patch，需验启动、用户主动断网、恢复与功耗。USB3/LPM01/boot-lpm01.img，31649792 B，db42adf7b9458d65005e070bcedd2f8f42ef60b312c338d0ae9e0c6f7185c521，仅增加 snps,usb2-gadget-lpm-disable。两包独立，不能一并刷。
- 配置 290 项零阻断、45 项待审，119 个模块、6832 导入、VINTF 通过，候选 WiFi02 的 685 个条目无 unlabeled。UG01 的 26 个 4 KiB 对齐 AArch64 文件哈希均匹配项目提取清单，只有 17 个 SSC 有显式豁免。USB3/Link01/alignment.tsv 中 9 个 QSEE/Goodix 项缺逐项批准依据，挂起刷写，不降低全局校验。先核可用的同机合规来源及批准记录。
- 自检按板级配置、同机读回、实时端点与关联时间判断。未替换系统实现，无旧项可删。生产接入点为 DWC3 设备树及 AIDL supplicant 原生配置，正反例见上。
