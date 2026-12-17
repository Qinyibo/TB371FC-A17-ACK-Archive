# [[TB371FC-M1-REPORT]] native122

- 单变量 boot_a，AOSP 原生 cpustatsd 保留。启用 vmlinux BTF，移除未启用的 DSI 延迟诊断。锁定 Ubuntu jammy pahole 1.22，16179 个旧导出保留，147 个 6.18.65 模块 8549 项校验通过。旧 modpost 5 项警告未增。
- 同机 UFS 启动，ADB 25.968 s，早挂载 6 ms，用户 0 RUNNING_UNLOCKED，A 槽成功。CPU 0–7 各 ringbuf 生产与消费 60 秒全部递增，PID 1392 一致。实机 SHA-256 a8d4f0328b0c3e3361035fefc44d6d9b81de6ad95ab7de281d7ffd5eec96a66e，64,122,880 B，vendor Thermal01 不变。
- 证据在 POWER/m1-btf-01/native122-live/，源码 aosp17/kernel/cpustats。旧 4.19 模块与叠挂还在。BPF 的 fuseMedia、dmabufStats 未解。下一项单独验 VSOCKETS，不能把 RAM01 当固化。

本地提交 24c87f97c699ae8bf3e8a68fd4e7ef5db7d86af8
