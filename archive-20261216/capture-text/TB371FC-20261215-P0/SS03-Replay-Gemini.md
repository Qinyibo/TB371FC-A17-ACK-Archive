# TB371FC · SS03 复刻与 USB 验收准备
本地 2d705f926cfa2b76a0464b033f3393a74fcd4f6b 仅提交复验记录并移除过期的固定模块数，正式清单未变。实机仍为 SS03 + UG01。以下路径相对 D:/capture/TB371FC-20261215-P0/。
- 25fe0c024 导出的基线应用原始 USB3/SS03/SS03.patch 后，在两份不同深度的干净构建副本各重编 typec.ko，产出的 boot.img 均为 31649792 B、8bcb0377989e3da01779c785ff15edc1728dc16aef55dc420a0bedee0940a0e8。镜像留在 WSL /mnt/aosp17/tb371fc-p0-clock-1215/align01/usb-replay-01/{first,second}/release/boot/。不能刷作 SS03 回退包。
- 与实机包比较，Image.gz、DTB、加载顺序、102/104 boot 和 13/15 vendor 模块逐字节一致。ramdisk 194 条目中 TCPM、Goodix 两项内容不同，另有四项 inode 编号不同。vendor 仍差 HI1339 和 CCI。6829 项导入无 CRC 冲突，现机 6832 项。290 项配置有 45 项待审。证据在 Align01/SS03-Replay/。
- USB3/UG02/UG02.patch 是单独的未提交候选。旧服务在第二次链接失败后可能把单功能错报成组合成功。原始代码主机注入复现，修后覆盖失败、重选和恢复。固件现用服务哈希 ce273970bc64，候选 102e9ae6d353c0f82e6a4d69d4dcfc6549fc4bc3647cae1535c7ca11a1492a28，A17 AIDL V2、16 KiB、依赖及符号检查通过。不是大文件卡住的已证根因。未打包或刷写，不与 LPM01 混测。
- 无线已配对时运行 USB3/Link01/typec_snapshot.py 获取单次现场。现仅在电脑连接状态验证，扩展坞等待机主。系统当前仅接受 sink/device，USB 高速和 DP 外屏分别验收。
- 自检以同机已验载荷、原始源树及提交清单为准。正例为两个构建目录输出相符，反例见 UG02 原始日志。原生监听依据 FunctionFS 事件，不主动复位或重试。九项厂商 ELF 仍缺明确授权，未解除门禁。
