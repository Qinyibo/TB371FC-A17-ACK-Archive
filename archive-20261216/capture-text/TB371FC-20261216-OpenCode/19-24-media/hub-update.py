import subprocess, json, sys
HUB = r'D:\TB371FC-Project\hub.py'
EVID = r'D:/capture/TB371FC-20261216-OpenCode/19-24-media/media-hdr-offline-audit.md'
items = [
    ('19', '离线核对 #19 HEVC 硬编：产品 media_codecs_c2.xml 当前仅 AVC/HEVC decoder + AVC encoder，无 HEVC encoder；独立 kHEVCEncoder 候选/R/HEVC 11例/24帧回解不等于正式服务；缺 V4L2ComponentStore/Factory/组件接口/输入分配器/颜色profile/实际服务选码/HIDL依赖/Main10与secure边界，保持无HEVC硬编声明不改XML'),
    ('20', '离线核对 #20 Venus 固件 fatal/重载：PNO01/FW06已补齐11份固件且PNO01有11/11实机证据，历史切硬解fatal与缺件重载根因未闭环；需安全验证重复打开/切编解/HFI/队列缓存/remoteproc/首帧与恢复负例，不故意制造崩溃，临时搜索路径非修复'),
    ('21', '离线核对 #21 4K高帧率：4K60合成图层FrameTimeline有记录，4K120 7200帧仅ImageReader收到非物理呈现；缺4K30/60/120真实素材≥60秒持续、实际呈现/掉帧/吞吐/热降频数据，不用512x512软件子任务或静音外放替代'),
    ('22', '离线核对 #22 第三方播放器/跑分卡顿：AnTuTu 4K AVC/HEVC独立进程两段记录HEVC第二段慢更新+频繁GC，VRI窗口更新率不等于解码帧率；缺同源纯Surface解码vs应用逐帧搬运/GC对照与真实第三方应用/CPU/掉帧/热稳证据，不读私人片源'),
    ('23', '离线核对 #23 内屏HDR：P1V04 verified 30帧HDR10静态像素/元数据与SDR清零，内屏hdrOutputType=SDR/supportedHdrTypes=[]且forceClientComposition/ BT2020_PQ图层；缺HWC/DPU色调映射/颜色范围/dataspace/DRM/面板真实10bpc亮度与SDR切换物理证据，不强开属性/位深/虚报XML'),
    ('24', '离线核对 #24 HDR10+/加密DRM：既有runtime scan media.drm服务未找到、DRM包列表空，商业加密内容/安全路径无实证；HDR10+动态元数据与加密DRM分开，缺合法受保护内容/证书/安全路径与第三方真实流媒体授权证据，不绕过DRM不虚报支持'),
]
for tid, msg in items:
    def run(args):
        p = subprocess.run([sys.executable, '-B', '-X', 'utf8', HUB] + args, capture_output=True, text=True, encoding='utf-8', errors='replace')
        lines = [x.strip() for x in p.stdout.splitlines() if x.strip()]
        return lines[-1] if lines else ''
    rev = run(['claim', tid, 'OpenCode-1216-A', '--result', msg, '--evidence', EVID])
    print(tid, 'claim', rev)
    n = run(['note', tid, 'OpenCode-1216-A', rev, '--result', msg, '--next', '保留现状不改产品配置/能力声明；需合法素材/安全现场/专项授权补实际服务、真实播放、HDR物理10bpc/亮度、HDR10+/加密DRM证据', '--evidence', EVID])
    print(tid, 'note', n)
    l = run(['leave', tid, 'OpenCode-1216-A', rev, '--phase', 'open', '--result', '已完成离线证据/配置核对；未改源码/配置/设备，剩余需安全素材/现场或授权', '--next', '等待合法测试素材与现场/专项授权；不做无证据XML/属性/DRM改动', '--evidence', EVID])
    print(tid, 'leave', l)
