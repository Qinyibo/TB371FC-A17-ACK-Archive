# TB371FC 230 · ACK 电量计加载候选

229 的 DTB 已有启用的 I²C3 和 MM8013@55，ramdisk 有同次构建的 mm8013.ko，只有机内 UFS 首阶段漏掉加载。230 在 Android 交接前补加载，超时后记录失败继续开机。检查了 12 项导入 CRC、vermagic、boot v2、同次 Image、DTB、命令行、其余 initramfs 数据和权限。

镜像 D:/capture/test-230-ack-load-gauge/test-230.img，56,909,824 字节，SHA-256 e4474df899bb22bc531264c916fdeb0f5c5e9c493e386f1f84df83a6fc9e4dec。离线已出镜像，真机尚未启动候选。平板停在原 TWRP。下一轮核对 MM8013 I²C 绑定及真实容量、电压、温度后，另测 SMB5 充电。普通 boot_a 与持久 FBE 仍待验收。

研究分支 exp/ack156-hardware-qualification，提交 e621f6046d6086f68781924c35b43cfebea7408c。
