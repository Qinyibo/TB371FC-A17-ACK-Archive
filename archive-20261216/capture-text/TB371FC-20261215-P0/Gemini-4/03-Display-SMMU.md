# 03 · 内屏 DPU 在图层切换前后出现成组 SMMU 地址错误

请独立审查这个问题。设备为联想小新 Pad Pro 12.7 2023（TB371FC / spinel，骁龙 870 SM8250-AC，Adreno 650），AOSP 17 QPR2 + ACK 6.18.65，UFS 直启。当前实机组合为实验内核 SS03 和原生 Vendor UG01。以下材料来自本机 2026-12-15 的采集及对应源码。你没有设备或仓库访问权，直接依据文中材料和公开上游源码交叉排查，缺证请标明。

请按“最可能原因与证据 → 最强反例 → 下一次只改一个变量的实机实验 → 何种结果推翻判断 → 最小源码改动与回退”回答。请优先给能区分假设的实验，列可核实的源码文件、函数和上游链接。不要把未知硬件行为讲成定论。测试时保护用户数据、调试通道和既有功能。禁用常驻保活、盲重试、固定延时、吞错、全局降性能、私有兼容桥和修改上游 Android framework。只做分析，不执行设备操作。

## 核心问题

内屏为天马双 DSI，原生 DRM/MSM、drm_hwcomposer、minigbm 和 Mesa。请判断这次异常更像图层切换时 DMA 地址生命周期错误、multirect 地址或元数据布局错误，还是其他问题。必须先确认请求来源。不要把 Adreno、Venus 和显示控制器混为一谈。

- 在同一次开机的内核时间 692.750122 到 692.799258 秒之间，平台诊断计到 20 条 TB371FC_SMMU cbndx=13 记录，约 49 ms。常规 fault 输出条数受日志限速影响。正式跑分页面约 746.308 秒出现，3D 场景约 749.470–859.348 秒，4K 视频测试约 1633 秒才开始。至 1668 秒检查尚无新增同类记录。不能由时间相邻认定安兔兔引发。
- 活跃 DTB 反编译显示 /soc@0/display-subsystem@ae00000 的 iommus 为 <0x31 0x820 0x402>。请按 arm-smmu 的 SID 与 mask 语义核对 0x820、0xc20。示例保留 IOVA 与状态字，省略内核指针。

```text
[  692.750083] arm-smmu 15000000.iommu: Unhandled context fault: fsr=0x402, iova=0x00000000, fsynr=0x2f0023, cbfrsynra=0x820, cb=13
[  692.750659] arm-smmu 15000000.iommu: Unhandled context fault: fsr=0x402, iova=0x00000d00, fsynr=0x2f0023, cbfrsynra=0xc20, cb=13
[  692.750757] arm-smmu 15000000.iommu: Unhandled context fault: fsr=0x402, iova=0x00000c80, fsynr=0x2f0023, cbfrsynra=0x820, cb=13
[  692.764020] arm-smmu 15000000.iommu: Unhandled context fault: fsr=0x402, iova=0x00000000, fsynr=0x2f0023, cbfrsynra=0x820, cb=13
[  692.764562] arm-smmu 15000000.iommu: Unhandled context fault: fsr=0x402, iova=0x00000d00, fsynr=0x2f0023, cbfrsynra=0xc20, cb=13
[  692.764660] arm-smmu 15000000.iommu: Unhandled context fault: fsr=0x402, iova=0x00000c80, fsynr=0x2f0023, cbfrsynra=0x820, cb=13
```

## 同次显示快照

card0-DSI-1，2944×1840 @ 144 Hz。两个全屏 FB 97、102，另外两个窄层 51×1840 和 360×1840。均见 AB24 与 DRM modifier 0x0500000000000001。全屏 pitch 11776 B，单个全屏对象 21946368 B。全屏管线有并行 multirect，快照内已用地址非零，时间上不能视为出错那个周期的原子寄存器读数。

```text
plane[42]: plane-0
	crtc-pos=2944x1840+0+0
	sspp[0]=sspp_0
	multirect_mode[0]=parallel
	multirect_index[0]=rect_0
	sspp[1]=sspp_0
	multirect_mode[1]=parallel
	multirect_index[1]=rect_1
plane[48]: plane-1
	crtc-pos=0x0+0+0
	sspp[0]=sspp_1
	multirect_mode[0]=none
	multirect_index[0]=solo
plane[54]: plane-2
	crtc-pos=2944x1840+0+0
	sspp[0]=sspp_2
	multirect_mode[0]=parallel
	multirect_index[0]=rect_0
	sspp[1]=sspp_2
	multirect_mode[1]=parallel
	multirect_index[1]=rect_1
plane[60]: plane-3
	crtc-pos=51x1840+0+0
	sspp[0]=sspp_3
	multirect_mode[0]=none
	multirect_index[0]=solo
plane[66]: plane-4
```

以下每行从标出的偏移开始连续四个 32 位值。SSPP0 的 0x138 为 0x00ff0001，0x1c8 为 0。请不要凭非零值直接认定 UBWC 是首因。

```text
====================sspp_0================
0x130 : 00000000 0000000f 00ff0001 0000000f
0x1c0 : 00000000 00000000 00000000 00000000
====================sspp_1================
0x130 : 00000000 0000000f 00000000 0000000f
0x1c0 : 00000000 00000000 00000000 00000000
====================sspp_2================
0x130 : 00000000 0000000f 00000000 0000000f
0x1c0 : 00000000 00000000 00000000 00000000
====================sspp_3================
0x130 : 00000000 0000000f 00000000 0000000f
0x1c0 : 00000000 00000000 00000000 00000000
```

**drivers/gpu/drm/msm/disp/dpu1/dpu_hw_sspp.c**

```c
// L57–57
#define SSPP_UBWC_ERROR_STATUS             0x138
// L76–76
#define SSPP_UBWC_ERROR_STATUS_REC1        0x1c8
// L341–344

	/* clear previous UBWC error */
	DPU_REG_WRITE(c, ubwc_error_off, BIT(31));
}
// L461–485
static void dpu_hw_sspp_setup_sourceaddress(struct dpu_sw_pipe *pipe,
		struct dpu_hw_fmt_layout *layout)
{
	struct dpu_hw_sspp *ctx = pipe->sspp;
	u32 ystride0, ystride1;
	int i;

	if (!ctx)
		return;

	if (pipe->multirect_index == DPU_SSPP_RECT_SOLO) {
		for (i = 0; i < ARRAY_SIZE(layout->plane_addr); i++)
			DPU_REG_WRITE(&ctx->hw, SSPP_SRC0_ADDR + i * 0x4,
					layout->plane_addr[i]);
	} else if (pipe->multirect_index == DPU_SSPP_RECT_0) {
		DPU_REG_WRITE(&ctx->hw, SSPP_SRC0_ADDR,
				layout->plane_addr[0]);
		DPU_REG_WRITE(&ctx->hw, SSPP_SRC2_ADDR,
				layout->plane_addr[2]);
	} else {
		DPU_REG_WRITE(&ctx->hw, SSPP_SRC1_ADDR,
				layout->plane_addr[0]);
		DPU_REG_WRITE(&ctx->hw, SSPP_SRC3_ADDR,
				layout->plane_addr[2]);
	}
```

## 请给可执行的判断

1. 从 SID、FSR、FSYNR、IOVA 的组合解释这批故障。近零 IOVA 和 0xc80、0xd00、0xd80 的间距支持什么假设？哪些寄存器位需要 SM8250 对应硬件文档才能解码？
2. 对照 plane update、FB 导入与 pin、atomic flush、vblank、旧 FB unmap 及两套 multirect 地址生效时序，指出最值得加一个低开销 trace 的位置和要记录的字段。如何识别快照滞后或状态位残留？
3. 给出只改变一个因素的对照和通过条件。历史上其他版本曾出现竖纹，线性缓冲区曾缓解，不能直接外推到这次。严禁永久关闭 UBWC、屏蔽 SMMU 报错、伪造地址、降刷新率或强制所有图层走 GPU 来换取表面稳定。
