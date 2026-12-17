# TB371FC M1 · Perfetto RAM01

当前早挂载 boot + Thermal01。真机在内存加载 ACK vsock 核心，77 个符号版本核对一致，traced 由 errno 97 恢复，连续两次观测 PID 18838 一致，间隔 693 秒，Perfetto 可查询 ftrace 和 sys_stats。未刷入、未改系统属性，重启失效。

证据及目标配置在 aosp17/kernel/perfetto。先单变量验 BTF，再以单独的 boot_a 验内建 VSOCKETS。不得把本次内存加载计为持久通过。

本地提交 896f641cc6d16d79814f1a46ef8a0ace6d61860c
