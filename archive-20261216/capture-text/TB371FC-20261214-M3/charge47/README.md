# 供电状态历史对照 · 2026-12-14

[8 次状态读数](compare.tsv) · [停充后复读](readback.log) · [亮屏后实机](device.log) · [模块复核](verify.log)

- 对照资料来自 D:/capture/TB371FC-boot-media-r1/charger-audit，且与本次启动分开。4 份旧记录中 1006/1007/1010 为 03/08/00。不能据此认定当时电池都在净充电，旧记录中的电池电流有充有放。
- 本次 1006 状态 47，1010 为 01，同机原厂 DT 的 CHGR 第 0 号中断为 chgr-error。1007 为 0c，后来又读到 4c。两组都有 bit 2，bit 6 并不稳定。110b 与 1310 和此前电脑 USB 供电记录相符。低三位状态 7 表示停充。电源输入和电池状态必须分开判断。
- [同平台 SMB5 定义](https://github.com/LineageOS/android_kernel_xiaomi_sm8250/blob/lineage-22.2/drivers/power/supply/qcom/smb5-reg.h) 中 10a2=1 对应 384 分钟，与本次约 383 分钟归零相近。[Google SM7250 实现](https://android.googlesource.com/kernel/msm/+/a80b2e0035e75c0460b54e2217ca0104631d547d/drivers/power/supply/google/sm7250_bms.c) 把 1007 bit 2 解释成计时到期。尚缺同机同次停充前后的寄存器，起算点与触发原因待复测。本轮未改保护和充电设置。
- 本次启动从熄屏零电流变为亮屏净放电，约 622 mA，电量从 5,358 降至 5,334 mAh；USB online 仍为 1，SMB1396 online 为 0。屏幕由外部唤醒，未发送唤醒指令。

## 上报候选

[02-usb.patch](02-usb.patch) 是对原始只读适配器的完整替换差异，取代 fuel45 同名 02 补丁，不能两者叠用。仍需配套 fuel45 的 01、03、04。新版本从设备树查找已枚举的 PM8150B，删除虚拟分配、硬编码 USID、按名称查找总线及反向查找电量计。保留原有供电节点父目录、电量计消费者关系和读错报错。未更改写入电流、保护计时器或快充控制。两个目录下独立编译相同，模块 15,480 B、18 个导入项与锁定 M3 内核匹配，checkpatch 0 错误 0 告警。现机和首轮候选设备树均有唯一匹配节点。尚未上机，没有更换首轮候选。
 
只读审查 5b208d17b0747cf8c83b0011e513c968 覆盖前版的事件通知链。与 ACK power_supply_core.c 对照确认供电变化单向通知电量计，获取供应方属性失败返回错误。错误期间旧缓存是否及时作废、模块卸载及真实插拔的时序仍需实测。WSL 工作区为 /mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/charge47 。
