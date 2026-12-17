# TB371FC 202–203 · 机内 EROFS 和 ACK 普通启动

提交 c559b000cd58e44305a8af6311a67c4734d12811。
202 通过 R108 诊断进入 ACK，五个机内逻辑分区只读挂载通过，已经写入的 system/vendor 以 EROFS 挂载并核对了配方中的头部哈希。USB 仅发送诊断触发并收日志。
203 只调整直接启动 ACK Image 的声明偏移，正常 boot_a 仍未出串口且约 15 秒回 Fastboot。正式路径继续开发 ABL 直接加载 ACK。
原始目录 D:/capture/test-202-ufs-erofs-correct-cnss/device-r1 和本目录 device-r1。