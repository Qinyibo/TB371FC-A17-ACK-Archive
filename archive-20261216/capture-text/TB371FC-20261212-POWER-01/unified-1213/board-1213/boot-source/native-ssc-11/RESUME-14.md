# TB371FC 2026-12-13 原生 Vendor 14 续编

Ubuntu-24.04 的证据目录为 `/var/tmp/tb371fc-power-1212a/unified-1213/board-1213/boot-source/native09`。监控服务 `systemctl status tb371fc-ninja-14` 由 systemd 单独运行。原进程 Ninja PID 373873，WSL 保活 Windows PID 26796 跟随监控进程退出。当前只有一个构建，不要再开第二个。检查 watch-14.log、stage-14.log，如果发生了中断续编再检查 stage-14-resume.log 和服务退出状态。watch-14.sh 只监视及续编，无刷机或重启。构建完成后必须独立检查 staging_dir.stamp、验收日志和最终镜像，不以进度行作通过证据。

原生 13 在 TB371FC-UNIT-A A 槽 TWRP 精确回读成功，但首启未出 ADB 回 Fastboot，后手动调试进 TWRP，未回退。boot 保持 58f5f9df，vendor_a 现为 e61e92bf。原 C208 的回退锚点及检查见 vendor13.py。严禁自动回退、盲目重试、写其他分区。Vendor 14 源码修复板名 spinel、平台 kona、首发 33、原厂补丁日期 2024-02-05，显式锁定 16384 和全局 ELF 校验，仍仅豁免 17 项已核准的 SSC。graph-14b.log 成功，583 文件与 12 个镜像参数相同。必须复跑 Vendor 打包门禁后才可单变量继续。DSP 职责迁移仍封存。源码仓库 `<HOST-HOME>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution`。未通过实机验收不得提交或 push。
