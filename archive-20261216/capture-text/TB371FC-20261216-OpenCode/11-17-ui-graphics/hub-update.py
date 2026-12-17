import subprocess, sys
HUB = r'D:\TB371FC-Project\hub.py'
EVID = r'D:/capture/TB371FC-20261216-OpenCode/11-17-ui-graphics/ui-graphics-offline-audit.md'
items = [
 ('11', '离线核对 #11：WR01已有22/318、24/342晚呈现、最长连2、vblank6.9444ms、旧tc_flush峰值未重现等基线；缺当前最终镜像FrameTimeline+Binder+GPU输入fence+atomic commit/DPU/vblank逐帧归属与多次完整采样，晚呈现不等于丢帧，不改Launcher/调度/刷新率'),
 ('12', '离线核对 #12：Gemini边缘重触已区分PagedView二次DOWN抢占/MOVE消耗与RecentsEdgeEffect/dampedScroll，552→452及85→74仅离线算例；缺真人按住/反拖200px/末段点击/实际显示证据，不改Launcher、不全局关动画/放宽误触'),
 ('13', '离线核对 #13：Launch01旧设置抽屉两轮32条4late/9dropped、29条3late/6dropped，约320ms发Home；宽度快照不能证明错位；缺≥3次完整动画按drawable/leash/clip/矩阵/上屏分层及安全测试界面证据，不改动画/系统策略'),
 ('14', '离线核对 #14：Prime01仅确认CPU7 3187200 OPP及schedutil回落，未改温控/调压；缺长负载热稳期频率/帧时间/调度/内存回收/功耗与温度曲线，需受控长时间现场，不做无人自动压力/发热'),
 ('15', '离线核对 #15：显示SMMU成组错误需按SID/cb/IOVA/plane/FB映射释放对齐显示切换；当前缺同轮SMMU fault/IOVA生命期/plane生命周期/显示切换时序trace，不改显示/SMMU代码，不猜测性改map/release'),
 ('16', '离线核对 #16：已核TB371FCSettings开关/config_show_smooth_display=true/peak_refresh_rate=144.0，60/120/144存在、72不在列表；缺真实UI入口可见可操作及切换后策略落实/实际帧率/功耗回落，配置值不等于行为验收，需机主现场'),
 ('17', '离线核对 #17：device.mk声明GLES3.2(ro.opengles.version=196610)、Vulkan1.3/level1/compute freedreno fragments，有settings-gl/vk与webgl/webvk历史采样；缺应用装载/Profiles/格式/同步/兼容/真实应用回归，不以ro属性或片段代替完整验收，不改GPU声明'),
]
for tid, msg in items:
    def run(args):
        p = subprocess.run([sys.executable, '-B', '-X', 'utf8', HUB] + args, capture_output=True, text=True, encoding='utf-8', errors='replace')
        lines = [x.strip() for x in p.stdout.splitlines() if x.strip()]
        return lines[-1] if lines else ''
    rev = run(['claim', tid, 'OpenCode-1216-A', '--result', msg, '--evidence', EVID])
    print(tid, 'claim', rev)
    n = run(['note', tid, 'OpenCode-1216-A', rev, '--result', msg, '--next', '等待安全现场/真人手势/真实应用/专项trace；保持当前产品配置，不改Launcher/动画/刷新率/GPU/显示/温控', '--evidence', EVID])
    print(tid, 'note', n)
    l = run(['leave', tid, 'OpenCode-1216-A', rev, '--phase', 'blocked', '--result', '离线核对完成，缺真机/现场/专项 trace 或应用授权，标记 blocked', '--next', '需现场或专项授权；保持隔离候选不刷写', '--evidence', EVID])
    print(tid, 'leave', l)
