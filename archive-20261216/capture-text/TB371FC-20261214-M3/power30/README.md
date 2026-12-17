# Power30 · A17 IPower V7 会话与 FMQ

**状态**　[实机原服务](installed.log) 仍为 Boot20 + Vendor21 的 Power V7，PID 567，Hint Session Support 为 false。没有改服务、刷分区或打开屏幕。测试进程在 /dev 的随机私有 tmpfs 目录运行后已清理。测试前后频率下限一致。无线掉线和恢复另见 [Wi-Fi 时序](../wifi31/first-loss.log)。

[候选补丁](power30.patch) 基于原工作树的设备目录。以 -p1 --directory=aosp17/device/lenovo/tb371fc 检查通过。保持 IPower/default V7 和原有服务域。Binder 与 FMQ 都由板级 Power 服务处理，按 TGID、UID 和会话 ID 隔离。共享策略请求仅涉及 CPU4–6 的最低频率，目标 1,171,200 kHz，单个请求上限 14 ms。以 144 Hz 约 6.94 ms 作为上报周期参考，超预算且非 GPU 主导或 CPU_LOAD_UP 才申请。保留原有 LAUNCH / INTERACTION / DISPLAY_UPDATE_IMMINENT，不修改线程亲和性、频率上限、温控或用户设置。该策略不等同于按线程 uclamp。未声称支持 GPU/CPU headroom、自动图形流水线或合成数据。

## 证据

- 在锁定的 A17 目标编译命令环境重建原服务，SHA-256 与平板上原服务匹配。按新增编译单元和共享依赖做独立编译，源码补丁在空目录重放后第二次输出也一致。[哈希](sha256.log) 与 V7 库依赖经 check_elf_file 检查，16 KiB 对齐通过。未重跑完整 Soong 及 Vendor 打包，候选哈希需对照正式图再次确认。
- [实际策略频率表](live-opp.log) 与 DTB 匹配。4 节点、4 hint、9 条动作。原 INTERACTION 对 GPU 的 305 MHz 请求正好等于现机最低频率，不能以此声称 GPU 已提频。未在无帧耗时证据时加大频率。[错误配置](negative.log) 覆盖无界、错节点、非法频点、空投票。
- [测试源码](Probe.cpp) 与候选共用 Sessions.cpp、真实 Android libfmq 及原机 libperfmgr。使用 GetFromJSON(config,false) 禁止启动写频率线程，无假 HAL、无服务注册。[最终记录](revised.log) 通过 64 槽填满后继续写入两条、旧 ID、乱序、坏时长、会话关闭与两个并存会话测试。71 是本测试进程收到的策略请求计数，不是物理提频次数。接口调用是同进程 C++ 调用，不替代 Binder 跨进程验收。第一次运行因 linker64 要求绝对路径在执行前退出，修正了测试脚本，未触及系统服务。
- WSL 工作目录 /mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/power30。测试脚本锁定当前 boot ID 和原服务哈希，不能跨版本复用。正式接入后须核验 Framework Session 支持、真实应用负载、会话间互不抵消、退出与熄屏归零、CPU/GPU 频率、帧耗时、热与功耗及 Power VTS，之后再允许计入 M3。
