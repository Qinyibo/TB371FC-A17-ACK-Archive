## 固化与冷启结果

- 仅更新 vendor_a。BoardConfig.mk 保留 Vulkan，device.mk 删除 nocompression 和新增七项预算，task_profiles.json 用 SFMainPolicy 对 display/cgroup.procs 写 0 迁移本进程全部现存线程，SFRenderEnginePolicy 与 TB371FCDisplay 指向专组。init.tb371fc.rc 在 init 阶段创建专组，两个背景组收回 0–3。HWC 的 ServiceCapacityLow 由 drm_hwcomposer-0002 补丁替换。
- power.tb371fc.rc 设 system:system 0644。Power.cpp 保留负值撤票和灭屏清理，INTERACTION 非负时长采用 JSON 动作时长，TopAppUclampMin 为 320 ms，频率票为 100 ms。LAUNCH 600 ms，ADPF_CPU 14 ms。p01p.votes 首轮离手 107.09 s，107.25 s 已见 policy4 下限 710400 kHz、uclamp 30%，107.45 s 采样为 0%。读数间隔约 100 ms。
- 重放板级 Soong 编译及链接参数，以单个 Ninja -j4 增量重编 Power.cpp，复用与相同源码对应的 PerfHints 和 Sessions 对象。旧服务复现 7f40b9bf3940d90e492b2fb3d1e3c913997994c38607bd53f989edf37ae3d7b4。两份独立候选输出同为 91241c85cb8f8fe890b8df7f91c85b71a662171c722e66c000ddc718ec113316。基于 HWUI01 的增量 EROFS 制作未覆盖全源码冷编。
- AOSP 17 的 mkfs.erofs 1.8.3 及 fsck.erofs 经 host.sha256 复核。首包差异检查发现符号链接模式变化，已弃用，最终包用原镜像文件权限清单重制。7 处预期差异，无其他内容或权限变动。674 项、0 unlabeled，task_profiles.json 为 vendor_configs_file。ELF 16 KiB 166 项、64 KiB 3 项、4 KiB 26 项均为原有例外。唯一变更的 HAL 依赖未变。host_init_verifier 通过。旧包负测触发 minigbm debug override。
- p01finalgate/check.tsv 共 290 项，阻断 0，含 47 项 review。115 个模块 Build ID 在 p01live.tsv 与原机全部相同，导入 6622 项、CRC 无阻断，WiFi01 boot_a 实读哈希与已验包一致，沿用 DTB。offline.log、p01prelive.log 和 p01coldlive.log 均 COMPATIBLE，由 AOSP 主机工具检查离线及重新从真机导出的 VINTF 元数据。检查器与差异记录见 p01delta.log、p01negative.log。
- 冷启后 A 槽成功，SF 29 线程、HWC 4 线程均为 /display、CPU 4–7，见 p01late.threads。7 个属性均正确，SF 8.5 ms、App 12.888888 ms，采样时有 19 个 QCOM 压缩 modifier 记录，DRM commit 失败计数为 0。采样时亮度设置 112，前两轮部分基线为 37，不能直接比较绝对电流。系统仍为 Permissive，相关 AVC 过滤未见新的目标拒绝，未验证 Enforcing。
- 5745 MHz Wi-Fi 已连接，3 包全回。指纹传感器 1 已注册、HAL 死亡计数 0，机主实际解锁待确认。安全相机后摄 49→108 帧、前摄 35 帧、切回后摄 42 帧，未拍照。64 位 c2.v4l2.avc.decoder 打开 qcom-venus-decoder，2700 帧全部进入 SurfaceTexture，时间戳全匹配，保留 Mesa DRM fd 同一性检测超时警告。见 p01accepted.jsonl、p0camP01.jsonl、p01video.log 和 p01video.live。
- 跨应用手势补充值为首个发往 swipe-up 监视器的 MOVE 到其后新开始的首个 Launcher VRI 关联显示帧呈现。设置 95.87/88.10/92.99 ms，Jelly 54.28/106.66/88.43 ms，横滑 106.91/106.96/108.01 ms。这个指标包含 Launcher 进入过渡的时间，不代表原应用画面的第一次响应。概览为按键，无 MOVE。直接 MOVE 样本详见主表，物理触摸和面板端到端需机主确认。
- 仍需关注概览 waitForBufferRelease 峰值 43.48 ms、横滑 tc_flush 峰值 40.03 ms、关闭抽屉 RT 单次 GPU 峰值 7.85 ms。未宣称全部低于 5%。亮灭屏附近仍有 Invalid present fence 日志。
- DeepSeek 只读审核 071be3e880fcba05a77883c76155912f 网络错误，由本机完成复核。当前工作树保留原有两份 SELinux 修改，未打包进本次差异，未提交。

## 镜像与回退

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| vendor-p0b01.img | 109228032 | 396036e253e6ff49c908ce5d0afb096fcb8a2951f694cd079ba9fbf438ad549e |
| vendor-hwui01.raw | 109223936 | 3e8e865b507e118c2cfbff5895dd0b13f39cdf37bb4f4dc1989d2dc706bcd192 |
| vendor-tu01.raw | 109223936 | bfdc3e4a1d3c25ea4dc36807138126fdaad63db24b96f7ba052c300e19da28f1 |

同目录 P0B01-restore-hwui01.ps1 与 P0B01-restore-tu01.ps1 为同机 TWRP 专用，均检查当前镜像与目标哈希。本轮未回退，保留 P0B01 供机主体验。
