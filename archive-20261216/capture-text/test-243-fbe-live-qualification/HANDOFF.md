# TB371FC 243 · 实机 FBE policy

提交 4fac0acd87e6703ab6013544f26cd7cfd9485567，分支 exp/ack156-hardware-qualification。
复用 236，不改镜像。A 槽 recovery 启动，认证 ADB 在 51.05 秒读到 sys.boot_completed=1。97 个实体 UFS 块节点只读。/metadata 为 RAM loop7，/data 为 RAM loop6 经 dm-default-key 的 F2FS。用户 0 CE 可用，CE/DE 都是 fscrypt v2、AES-256-XTS 内容、AES-256-CTS 文件名，密钥标识不同。两个卷都在 RAM。尚未验证实际 UFS userdata、跨重启和 PIN。
探针源码 tools/ack-workflow/read-fbe-policy.c。完整证据 D:/capture/test-243-fbe-live-qualification/resumed/adb-live.jsonl 的 fbe-live-proof。CDC 控制台曾因 GBK 输出退出，随后从同一启动恢复采集。原 TWRP 与 boot_a 均回读一致，设备原 TWRP、63%、充电中。
