# TB371FC 236–237 · 普通启动交接

- 234 已验证机内 UFS system/vendor、RAM 加密 data 与 Android 启动完成。235 用原始 Image、237 用等价 gzip Image，两个普通 boot_a 对照在 15.44 和 15.42 秒回 Fastboot，CDC 0 字节，无 ADB。
- 236 只改变 Image 的 gzip 编码，解压后与 234 逐字节一致。通过 recovery_a 时 50.08 秒达到 sys.boot_completed=1。候选 SHA-256 320f5e46b0f304b4b4b71d3587bbdfdb66dec9243d5bde91e240c4c832379cbf，路径 D:/capture/test-236-gzip-loader-control/test-236.img。
- 237 普通启动候选 D:/capture/test-237-gzip-normal-control/test-237.img，SHA-256 61245d76d1ea588b45f0afadeaf53e146353d6937e204be1ba8a20fa127397f1。原 boot_a 已恢复。原 TWRP、vendor_a 和 misc 完整读回匹配基线，最后停在原 TWRP，电量 64%。
- 回到 TWRP 后仅只读取证。logfs 文件系统空，和 235 后哈希相同。logdump 只有 MARKER-AT-60M，无本轮引导输出。与既往 203 text_offset 对照和 224 pstore 对照一起看，需要 USB 初始化前的直接观测。可交叉排查同机 UART 接收点和电平，或另一条经阳性对照证明可用的只读观测通道。
- GitHub 研究分支 exp/ack156-hardware-qualification，提交 2ffd6348d09b4d3d1f74beb0584778100b437b72。
