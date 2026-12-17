# 241 · 同机原厂充电保护只读核对

研究分支 exp/ack156-hardware-qualification，提交 825b085a68bdec26e9c1850995d0af51ec4cf2af。
原厂 TWRP 实时 FDT 972920 B，SHA-256 a7b7c1943a1594de7e765dcba859c68124cb27f1511c871dd3dd797bdd247c57。采集在 D:/capture/test-241-smb5-board-audit/。
PM8150B SID 2，原厂实时充电限值 4.450 V / 3.000 A。主机口 USB 输入 478.8 mA，净电池电流 0，63%、27.5 °C。设备仍在原 TWRP。现有 SMB5 v4 回移的 probe 会改限流、主动开启充电并关闭充电器 watchdog。板级 JEITA、热降额、SMB1390 和 GPIO 路径尚未接齐。只读取证，未刷写。
原生开机仍见 236 recovery 从内置 UFS 启动 Android 通过，237/239/240 普通 boot_a 在约 15 秒回 Fastboot。下一步需要普通路径可观测的早期执行证据。
