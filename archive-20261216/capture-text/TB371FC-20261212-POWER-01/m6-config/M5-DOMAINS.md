# [[TB371FC-M5-REPORT]] C208 正在运行的旧域

延续同一启动。原来的 59 条 rc 入口按 init.svc 和 init.svc_debug_pid 查状态，采集前后核对 boot_id 和 PID。33 个 running 的 /proc/PID/exe 路径与 SHA-256 均与 C208 对应可执行一致。另 26 条本次未运行，不能直接判为废弃。

使用隔离图自己的 host/linux-x86/bin/checkpolicy -b -M -C 反编译完整 precompiled_sepolicy，SHA-256 94e857a9ee7b741df0faffd33e21beb2e16e9727b9e6854c68d0c7b0153edd5b。2376 个具体类型，与 33 个 PID 的 /proc/PID/attr/current 所见 32 个不同旧域交集为 0。不能用单独 vendor_sepolicy.cil 代替完整策略作此检查。这是旧域名称不兼容的证据，未证明所有服务都需要按旧名重建。

保留 C208。禁止整包替换策略或创建空域。先核对 thermal-engine、vendor.rmt_storage、vendor.sensors.qti、vendor.tb371fc_hexagonrpcd_sdsp、vendor.tb371fc_pd_mapper、vendor.tftp_server 的实际设备和 Binder 消费者。可走两个方向，原生已有等价域的逐个验证标签与权限，仍需板级守护进程的按实际依赖建立最小域。禁止未验证就删掉。源数据仅存本机 POWER/m6-config/mapc208.py、c208-real-pids.tsv、c208-map-compare.log。只读，未生成可刷包。

本地提交 4efdae82e4a60448077d0ee1ed50146a3fab0fbd
