# UG01 · Android USB 用途通知

在 SS02 测试内核上只更新 vendor_a。Android 17 的 android.hardware.usb.device 特性使 SystemServer 启动 UsbService。板级 RRO 开启现有 UDC sysfs 监听。AIDL IUsbGadget V2 管理 FunctionFS 组合，端口角色仍由原 IUsb 服务处理。未声明主机或配件能力，未接入 USB 网络共享。默认保留 ADB，未提升外部文件访问权限。

实机 Android 17 在通知栏显示「正在通过 USB 为此设备充电」和「点按即可查看更多选项」。点击进入 Settings$UsbDetailsActivity，选择文件传输后出现系统身份验证。此阶段仅确认通知、设置入口和 ADB，MTP、PTP 的主机识别与数据传输另验。当前为 permissive，未验收 enforcing。启动时框架仍会尝试旧 android_usb 节点，随后原生 UDC 监听报告 CONFIGURED。

USB 3 另行验证。Windows 当前端口 3 与 23 配对。驱动回读 PS5169 普通 USB 反插模式从 0x80 变成 0xd0，实际速率仍为 high-speed。SS02 首次记录过 bootstrap-apexd-failed，同包重启完成。供电声明尚需核对。

本地 vendor-usb01.img 共 109772800 字节，SHA-256 635bb7b8f929d836ec41522f2df6f3ee5e0f852d9ac0f4890ef6285daf653af7。TWRP 与 Android 回读一致，119 个模块 Build ID 匹配，6832 项导入无冲突，实机 VINTF COMPATIBLE，683 项标签检查无 unlabeled。增量编译及打包通过，未做整机冷编。证据在 D:/capture/TB371FC-20261215-P0/USB3/UG01/，同层上两级有 ug01-flash.log 与 ug01live.tsv。

本地提交 d51343f018e95bc835643899229c9dc4aa792ccf。后续用户在平板上完成验证，实测 MTP + ADB 共同启用，USB PID 4ee2，Windows WPD 的 wpdmtp.inf 启动，Android 的 MtpService 同时注册机内存储和 SD 卡。详见 USB3/UG01/mtp.txt。PTP 和 USB 3 速率另验。
