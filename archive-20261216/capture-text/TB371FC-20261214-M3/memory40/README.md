# M3 · LMKD 与内存交付链

同次启动 Boot20 + Vendor21，屏幕关闭，未启动播放器或改变设备属性。没有写分区、改变交换设备、写入 cgroup 或触发内存压力。

## 现机

[实机读数](live.log) · [PSI 触发器与异常样本](psi-verify.log)

- LMKD 进程 332 通过 fd 5 和 6 监听 /proc/pressure/memory，均已用 EPOLLPRI 注册到事件循环，fd 128 是普通读者。已在 verify_tb371fc.sh 的只读路径加入检查。本地提交 113fc82b8c69eac29f8a3af23cc8c02a9e05b52e。实际只运行新检查段，5 项故障样本均被拒绝，包括去掉注册、改变监听标志、重复同一 fd、用只读 fd 代替、去掉写入权限。日志中 FAIL 为负例预期输出。尚未实测内存压力下回收效果，未运行包含播放和亮屏动作的全量验收。
- A17 system/memory/lmkd/lmkd.cpp 的 init_monitors 直接调用 init_psi_monitors，libpsi/psi.cpp 用 O_WRONLY 和 EPOLLPRI。当前系统 ro.lmk.use_psi 为空仍可正常注册。下次集中调整产品清单时复核冗余属性，不因此重建 Soong。
- 现机 aconfig 已生效，mmd.enabled_aconfig=true。但 mmd.zram.enabled 未设，mmd_setup 为 stopped，setup_complete 未设。/sys/block/zram0 存在，初始状态 0、容量 0，SwapTotal 0。A17 system/memory/mmd/src/properties.rs 的 is_zram_enabled 对空值返回 false，mmd_setup.rs 会在初始化前返回。与现象一致。实际未取到这次 setup 的早期日志。init.tb371fc.memory.rc 未在现机系统加载，两个 apps 软限制仍为 max。
- 当前允许的 boot/vendor 升级不能交付 system/build.prop 和 system/etc/init/init.tb371fc.memory.rc。保留平台职责，不使用 vendor 跨域补写、setprop、手工 swapon 或改用户数据。

## 源码与增量验证

[合并策略](recheck.log) · [增量](build.status) · [交付文件](delivery.log) · [故障样本](negative.log)

- 按实机节点标签，用同源 libsepol 与 modules35 的 merged-202704 检查 8 项权限。init 允许写 cgroup_app，但不能写通用 proc:file。旧脚本给 /proc/sys/vm/swappiness 写 100 会受阻。源码删去这一行，保留内核默认值，无新增授权。两项 apps 限额分别为 5.5 GiB 和 3 GiB。A17 init.cpp 在 init 事件前排入 SetupCgroupsAction。该 rc 修改尚未上机，暂未提交。
- 复用既有图，仅指定 system/build.prop 和 system/etc/init/init.tb371fc.memory.rc 两个目标，无 Soong 重算。预检 141.916 秒，实际 19 步 12.459 秒，javac 有 4 条关于 -source 21 未指定 system modules 的选项警告。11 个属性唯一且值匹配，host_init_verifier 通过，已生成 rc 与仓库一致。检查主动拒绝旧 rc、重复冲突属性和缺少启用属性三种错误。
- A17 取 sysconf(_SC_PHYS_PAGES) 计算 50%，先取整页再乘页面大小。本次实测 1,909,465 页、4,096 字节，代入候选参数推算 3,910,582,272 字节。正式验证时按新启动页数重算，不能把估算当成实际 SwapTotal。新内核同时有 LZ4、ZSTD 与 LZO，当前产品明确选 lzo-rle。
- 本轮没有生成完整 system 镜像，未变更原先的九项补丁重放锚点。未执行六层整包门禁，未进入刷机环节。
