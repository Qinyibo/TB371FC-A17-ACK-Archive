import subprocess, sys
HUB = r'D:\TB371FC-Project\hub.py'
EVID = r'D:/capture/TB371FC-20261216-OpenCode/38-46-release/release-readiness-offline-audit.md'
items = [
 ('38', '离线核对 #38：已有SS03增量复刻2d705f926两次boot.img相同8bcb0377...、115/119模块字节一致、剩余TCPM/Goodix/HI1339/CCI与CPIO inode差异；M6两次clean kernel输出相同boot.img be6f50.../1710导入零冲突/90配置47待审；但缺kernel+device+vendor→boot/vendor/systemimage完整洁净构建与逐字节对照、闭源来源/工具链/全量SHA锁定，当前3未提交文件，Align01/Review禁组合刷写'),
 ('42', '离线核对 #42：设备仍androidboot.selinux=permissive/permissive=1；日志有InputReader pwrkey event_count、storaged mmcblk0/stat、NPDecoder tmpfs memfd等permissive AVC线索；sepolicy/file_contexts+hal_tb371fc.te与device.mk仍为未提交他人修改不可直接合并；缺最新已验源 enforcing重建、完整AVC/checkpolicy/secilc/neverallow/正式冷启/VINTF/P0回归，不能以live enforcing或豁免冒充收口'),
 ('44', '离线核对 #44：已有局部设备体验与Touch02休眠恢复，但无完整多轮睡醒/旋转/Wi-Fi开关长稳矩阵、通过/中止次数、首异常同机日志/crash/tombstone/温控/待机功耗；默认静默禁止自动睡眠/解锁/播放/发热与带坞合盖，需安全现场长时窗口'),
 ('45', '离线核对 #45：ro.virtual_ab.enabled等为空、DM_SNAPSHOT/DM_VERITY_FEC未开、/metadata/ota/state 0字节、snapshots空、apexd-snapshotde stopped、update_engine running、bootctl/update_engine_client存在；update_engine运行不证明Virtual A/B/OTA回滚；缺B槽/成功标记/回滚实测，B槽/GPT/bootloader禁止或专项，标记blocked'),
 ('46', '离线核对 #46：已有clean kernel复现boot.img be6f50.../1710导入零冲突、SS03增量重放/SD02/WiFi门禁记录；但工具链与90配置47待审、闭源来源/提取链未全锁、当前3未提交文件，缺不同开发者/独立机器按锁定输入完成boot/vendor/systemimage逐字节复现与差异清单，不能按SHA清单替换/只改CRC宣称同源，禁止自动push'),
]
for tid, msg in items:
    def run(args):
        p = subprocess.run([sys.executable, '-B', '-X', 'utf8', HUB] + args, capture_output=True, text=True, encoding='utf-8', errors='replace')
        lines = [x.strip() for x in p.stdout.splitlines() if x.strip()]
        return lines[-1] if lines else ''
    rev = run(['claim', tid, 'OpenCode-1216-A', '--result', msg, '--evidence', EVID])
    print(tid, 'claim', rev)
    n = run(['note', tid, 'OpenCode-1216-A', rev, '--result', msg, '--next', '等待专项构建/独立环境/设备冷启/安全长时窗口/B槽OTA授权；保持现状不改配置/槽位/设备，不自动push/回锁', '--evidence', EVID])
    print(tid, 'note', n)
    l = run(['leave', tid, 'OpenCode-1216-A', rev, '--phase', 'blocked', '--result', '离线证据与缺口已核对，缺专项授权/独立构建/长时现场条件，标记 blocked', '--next', '保持当前基线；待专项计划与安全条件后再单变量推进', '--evidence', EVID])
    print(tid, 'leave', l)
