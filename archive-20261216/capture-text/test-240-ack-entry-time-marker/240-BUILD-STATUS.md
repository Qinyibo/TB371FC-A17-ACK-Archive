# 240 目标和上机判据

DeepSeek workspace-write 任务 cae4f4ea59b85c6becdcf9e0f7479ce7。任务运行时只进行独立的打包和证据脚本工作，终态后才审阅并采用交付。

目的为获取 ACK 非常早的可确认执行证据。0 秒和 4 秒镜像使用同一预早期代码布局，仅替换经两次汇编核对的整条同位置机器指令，保持 Image header 与其余内容相同。保留 238 的 recovery 控制、236 的正常路径 payload、230 经验证的回退与签名校验流程。

先只做 recovery 的 0 秒和 4 秒阳性对照。用 Windows USBHUB3 同一物理口时间与串口/固件日志交叉核对。两轮都必须确认返回 Fastboot，并回读原 TWRP 后才继续。4 秒相对 0 秒 USB 首次出现明显顺延约 4 秒才算实测校准。如果不成立，不把该标记用于普通启动归因。如果普通启动出现可重复约 4 秒位移，可说明 ACK 执行到该时间点。缺少位移只构成有限阴性，因为独立超时或时钟条件可能产生同样现象。

同一路径 baseline 隔离 build 成功，真实基线 Image SHA-256 cdbe02274320680aa73c0451c7f52c4308c568f6bdd07950ea3ee1bbced8b12e。D 盘的 build-entry.sh、pack-entry.sh、run-recovery.ps1、summarize-cycle.py 已准备。源文件、包与真机仍待下一阶段核验。
