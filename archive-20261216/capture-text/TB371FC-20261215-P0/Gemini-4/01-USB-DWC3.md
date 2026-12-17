# 01 · 有线 ADB 大文件偶发停传，定位 USB 2.0 OUT 链路

请独立审查这个问题。设备为联想小新 Pad Pro 12.7 2023（TB371FC / spinel，骁龙 870 SM8250-AC，Adreno 650），AOSP 17 QPR2 + ACK 6.18.65，UFS 直启。当前实机组合为实验内核 SS03 和原生 Vendor UG01。以下材料来自本机 2026-12-15 的采集及对应源码。你没有设备或仓库访问权，直接依据文中材料和公开上游源码交叉排查，缺证请标明。

请按“最可能原因与证据 → 最强反例 → 下一次只改一个变量的实机实验 → 何种结果推翻判断 → 最小源码改动与回退”回答。请优先给能区分假设的实验，列可核实的源码文件、函数和上游链接。不要把未知硬件行为讲成定论。测试时保护用户数据、调试通道和既有功能。禁用常驻保活、盲重试、固定延时、吞错、全局降性能、私有兼容桥和修改上游 Android framework。只做分析，不执行设备操作。

## 核心问题

电脑向平板持续发送数据时偶发停住。要判断是主机停止发送、USB 事务没有恢复、DWC3 接收队列丢失进度，还是 FunctionFS / adbd 卡住。请把这个故障与 USB 3 没协商成功分开。

## 实测与反例

- Windows 平台工具 37.0.1，LIBADBUSB。主板后置蓝色口、原装线。Android UDC 实测 high-speed，DWC3 上限 super-speed-plus。Fastboot 也曾实际协商 USB 2.0。无法仅由接口颜色判定数据线支持 SuperSpeed。
- 有线 ADB push -Z 的目标是 /dev 下的临时内存，绕开 UFS 文件写入。另用已配对的无线 ADB 旁路读取。一次 109772800 B 传输在文件 18939904 B 处停住，105 秒超时，DWC3 中断停在 3981，亮屏后无恢复。另一轮通过系统 USB Gadget 复位后有线重新枚举，adbd 和 system_server PID 未变。复位仅用于诊断。
- 以下各行是不同窗口，按 Windows UCX OUT 请求和板端 EP1 OUT 完成字节计，包含 ADB 协议头。最后一列为主机在途请求长度。板端跟踪保留数等于写入数。cmd-1g 在停传后旁路采样也超时，不当作文件自然传输超时。

```text
窗口         主机提交B  主机完成B  板端完成B  板端领先B  在途B
off-a       109842738  109842738  109842738        0 []
off-b       109844682  109844682  109844682        0 []
off-c        97871358   97609182   97740254   131072 [262176]
cmd-1g      123655522  123279778  123394466   114688 [375744]
bright-01   109837718  109837718  109837718        0 []
```

两个失败窗口板端完成量分别领先 8 和 7 个 16384 B。按 AOSP packages/modules/adb/daemon/usb.cpp 的 8 个读请求初始化，逐个 queue 加一、giveback 减一。该方法估算的是软件在途数，无法确认硬件消费 TRB 的时刻。

在早期六个完整窗口中，主机请求内部出现 17 次队列归零，15 次恢复。off-c 和 cmd-1g 最后两次重新排队分别只用了 227 和 923 微秒。cmd-1g 故障前另有一次空窗长达 1707 微秒仍然恢复。故障时已回填 8 项且 TRB 仍由硬件持有。最新亮屏 bright-01 双向哈希相同，三次空窗 266、45、566 微秒均恢复。反向单独读 1 GiB 两次也通过。旧 on-b 跟踪溢出，已排除。

## 现场寄存器和原生开关

```text
bright-01  Sleep  GEVNTCOUNT(0) = 0x00000000  DCFG = 0x00e0091d  DCTL = 0x8cf00000  DSTS = 0x008ab458
off-c  Sleep  GEVNTCOUNT(0) = 0x00000000  DCFG = 0x00e008c5  DCTL = 0x8cf00000  DSTS = 0x008b6550
cmd-1g  Sleep  GEVNTCOUNT(0) = 0x00000000  DCFG = 0x00e008cd  DCTL = 0x8cf00000  DSTS = 0x008aa740
```

**drivers/usb/dwc3/gadget.c**

```c
// L4311–4326
	/* Enable USB2 LPM Capability */

	if (!DWC3_VER_IS_WITHIN(DWC3, ANY, 194A) &&
	    !dwc->usb2_gadget_lpm_disable &&
	    (speed != DWC3_DSTS_SUPERSPEED) &&
	    (speed != DWC3_DSTS_SUPERSPEED_PLUS)) {
		reg = dwc3_readl(dwc, DWC3_DCFG);
		reg |= DWC3_DCFG_LPM_CAP;
		dwc3_writel(dwc, DWC3_DCFG, reg);

		reg = dwc3_readl(dwc, DWC3_DCTL);
		reg &= ~(DWC3_DCTL_HIRD_THRES_MASK | DWC3_DCTL_L1_HIBER_EN);

		reg |= DWC3_DCTL_HIRD_THRES(dwc->hird_threshold |
					    (dwc->is_utmi_l1_suspend << 4));
// L4341–4351
		dwc3_gadget_dctl_write_safe(dwc, reg);
	} else {
		if (dwc->usb2_gadget_lpm_disable) {
			reg = dwc3_readl(dwc, DWC3_DCFG);
			reg &= ~DWC3_DCFG_LPM_CAP;
			dwc3_writel(dwc, DWC3_DCFG, reg);
		}

		reg = dwc3_readl(dwc, DWC3_DCTL);
		reg &= ~DWC3_DCTL_HIRD_THRES_MASK;
		dwc3_gadget_dctl_write_safe(dwc, reg);
```

## 请优先裁决

1. 正常空闲与故障快照都显示 Sleep。怎样抓到真正的 L1 进入、退出及首包完成，排除快照滞后？Windows UCX 完成不等同于总线 ACK，何时必须用 USB 分析仪？
2. 7/8 个分块差值与主机请求边界、短包、NAK、Update Transfer 的关系是什么？列出下一次最小 ETW、DWC3 和 FunctionFS 观测字段。
3. snps,usb2-gadget-lpm-disable 单变量 DTB 仅离线准备。现有证据够不够上机对照？若不够，指出先抓哪一项。不能用分块续传、永久禁省电、切换 USB 后端或反复重启 ADB 冒充修复。
