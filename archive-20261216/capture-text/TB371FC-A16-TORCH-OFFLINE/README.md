# TB371FC 原生 A16 / ACK 6.18.65 手电筒：离线板级候选

仅供 bench 计划核对；未绑定驱动、未试灯、未生成可刷包。基线是 2026-12-06 UNIFIED-FULL 板级 DTB，SHA-256 bbc2bc8c09bb4e754551fc72edfc4212be2b566f028ff8c980ba2182184d85b8。不要应用在别的 DTB 或 HW SKU 上。

原厂实时树：PM8150L SID 5 的 0xd300 为 qcom,qpnp-flash-led-v2；camera-flash0 的 torch-source 指向 torch_0（通道 0，原厂标称 300 mA、最大 500 mA），switch_0 mask 1。原生缺 SID 4/5 及 flash 节点，且 LED flash 类没编译，HAL 也没有后端。这里按原生 qcom,spmi-flash-led 绑定，提供 SID 4（主 SID，SID 5 获取 revid）和 SID 5，仅放通道 0，ACK led-sources 从 1 开始。首测 DT 仅 50 mA 上限，省略闪光和亮起的硬件路径；不加其他 PMIC 子节点、不更改原有节点。

离线验证：dtc -@ -I dts -O dtb -o torch.dtbo tb371fc-torch-only.dtso
fdtoverlay -i unified-board-full.dtb -o torch-board.dtb torch.dtbo
python3 verify-torch-board.py unified-board-full.dtb torch-board.dtb

驱动准备：用同版 ACK Android clang r596125 与完整构建输出来合并 torch.fragment.config，检查 LEDS_CLASS_FLASH 及 LEDS_QCOM_FLASH 的最终配置、两个模块依赖和 ABI。内核识别 0x18 类型 / PM8150 3ch 0x04 subtype，注册时会写 torch clamp；上机首步必须有机主授权、用已审核独立启动候选，不只凭 DT 成功就 live bind。启动灯应熄，按实际灯亮/灭、时间、电流/温升判定。用低档短按单次，无限时默认点亮、盲写寄存器、扩大权限和拍照闪光均不在范围。

HAL 后续：只认经 provenance 核对的 /sys/class/leds/white:torch；存在并且实际可控时才对 rear ID 0 广播 torch availability。后置 metadata、callbacks 和 in-camera torch 目前不一致；保持前后摄其他功能原样。Linux brightness_store 通过 LED core 异步执行，因此写入成功或亮度缓存不等于硬件成功；不能用它假造已点亮和已关闭。Android 照片闪光（SINGLE/AE strobe）保持不支持。DAC 按 camera 组、SELinux 按真实 canonical devpath 精确授予实际 vendor provider；不要放开 sysfs 通用写权限。

