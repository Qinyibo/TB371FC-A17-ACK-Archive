# Pre-reboot rescue summary (read-only, 2026-12-16)

Host time of rescue: ~17:40-17:45 +08:00 (device clock +5h, device 22:40-22:45)

## Direct findings
- /data mount (/dev/block/dm-46, f2fs) still RW, errors=continue.
- /sys/kernel/debug/f2fs/status: `partition info(dm-46). #0, RW, CP: Error` -> F2FS checkpoint error state; writes return EIO.
- SCSI disk /dev/sda: ioerr_cnt=0x3, iotmo_cnt=0, state=running.
- UFS: critical_health=0, life_time_estimation_a=0x01, life_time_estimation_b=0x01; device_lvl_exception_* read failed (not supported).
- /sys/fs/pstore empty.
- Earliest logcat EIO: device 12-15 21:21:32 (host ~16:21:32) in system_server pid 786 writing /data/system/batterystats.bin.new.
- SIGBUS: device 12-15 21:36:08.917 pid 786 (system_server) tid 848 AppOpHistoryHel, libsqlite walTryBeginRead -> BUS_ADRERR.
- First zygote abort: device 12-15 21:36:10.743 `Error changing dalvik-cache ownership : I/O error`.
- Boot time: from device clock/uptime, device ~19:51:32 (host ~14:51:32); first EIO ~uptime 5400s (1h30m), SIGBUS ~uptime 6276s (1h44m).
- Ring buffer wrapped: earliest current dmesg = uptime 9278.78s (device ~22:26, host ~17:26). Kernel messages from first error at ~21:21 are overwritten by zygote crash-loop log spam; cannot recover initial trigger source from dmesg.
- `logcat -b kernel` earliest 22:40 only. `logcat -b all` retains earliest EIO 21:21:32.

## Files
- dmesg-full.txt (41378 lines, starts 9278.78s)
- proc-mounts.txt / proc-self-mountinfo.txt / df-data.txt
- f2fs-debugfs-status.txt, f2fs-labeled.txt, scsi-counters.txt, ufs-health.txt
- earliest-eio-context.txt, crash-early.txt, logcat-earliest-timestamps.txt
- dmesg-coverage.txt, dmesg-strict.txt
