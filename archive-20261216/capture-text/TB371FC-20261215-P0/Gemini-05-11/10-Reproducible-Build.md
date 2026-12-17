# 10 · 同源构建与在机版本仍有差异，怎样让社区从干净源码复刻

请作为独立工程师交叉核查，仅使用本文件中的现场材料与可查证的公开上游资料。机型是联想小新 Pad Pro 12.7 2023，TB371FC / spinel，骁龙 870（SM8250-AC），AOSP 17 QPR2，ACK 6.18.65，机内 UFS 直启。截至 2026-12-15，在机组合 WR01 boot + UG01 vendor。WR01 相对 SS03 的启动包只变更 ath11k.ko。文中早期测量只代表各自版本。文件可独立阅读，你没有本机、固件或私有仓库访问权。

目标是原生、稳定、可复现、方便社区移植。只做分析，禁止操作设备、改分区或索取凭据。不要引入常驻看门脚本、固定延时、隐性回退、吞错、全局替换库、虚假能力声明、降低安全或热保护。不要建议重新开发已验通的部分。

## 目标

审查目标是让其他开发者从锁定源码和可合法提取的必要厂商输入重新编出已验效果。请分开看四个层级：同一源码跨路径一致，产物与实机内容一致，Android 真实消费者通过，第三方可独立复刻。请聚焦能让这四项收敛的一条主线，不另造打包系统。

## 两组实验必须分开

1. 统一构建的旧 SD02 组合，两份不同目录深度的干净内核构建得到相同的 Image、Image.gz、导出表、116 个模块和 31608832 B boot.img。SHA-256 be6f50d892a50d084a5d5c54c8d65dbfbd895d46f0fb65c780d92bfb42ec27bf。该结果只覆盖旧版本。
2. 在隔离源码副本重放 SS03 的增量后，两目录 boot 均为 31649792 B，哈希 8bcb0377989e3da01779c785ff15edc1728dc16aef55dc420a0bedee0940a0e8。实机原 SS03 的同尺寸镜像为 36c35f0136ed6016b37cf6d306774806bf02ab232c8918e5984f7464953663bd。Image.gz、DTB、模块加载顺序一致。boot 模块 102/104、vendor 模块 13/15 字节一致。差异落在 qcom_pmic_tcpm、tb371fc_goodix_fp、hi1339_raw、i2c_qcom_cci；另有 4 项 ramdisk inode 编号不同。统一复刻导入数 6829，在机 6832。两个版本都可能通过 CRC 检查，因此仅凭 CRC 无法选定真源。
3. WR01 单驱动实验先用旧模块重建出与 SS03 完全相同的启动包，再从相同输入只变一个模块。194 个归档条目仅变 lib/modules/ath11k.ko。新包读回 35ca16aed81b68a85f05187cad5a6e361c0f6e399719e8f0ff26e97129158c44。第二路径将修复拆成两份重编，带符号和去符号模块均匹配。WR01 的 119/119 实装 Build ID 与本次选用文件一致，6832 导入零冲突，VINTF 通过。此事实没有消除上面的四个历史模块差异。

## 构建输入与约束

- 内核使用 LLVM r596125、pahole 1.22，固定构建身份、时间与调试路径。BTF 类型收集单任务，其余内核 -j12。Android 单 Ninja -j4，同一构建图只按需重算。RAM 启动封装仍有锁定模板依赖。
- 目标为 64 位系统。自产 ELF 16 KiB 对齐。当前内核 4 KiB 页，196 个目标中 170 个满足对齐，另 17 个 SSC、7 个 QSEE、2 个 Goodix 有逐文件哈希例外。全局检查保留。Vendor 683 个对象无 unlabeled，但 SELinux 仍为 Permissive。配置检查 291 条零阻断、45 项待审。
- 下方为实际板级构建入口片段，不要建议用现有旧二进制回填差异。

**aosp17/kernel/unified/build.sh**

```bash
   14  export ARCH=arm64 LLVM=1
   15  export KBUILD_BUILD_TIMESTAMP="Fri Dec 11 12:34:53 CST 2026" KBUILD_BUILD_VERSION=4 KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=builder
   16  export SOURCE_DATE_EPOCH=1796963693
   17  test "$(pahole --version)" = v1.22
   18  clang --version | grep -F r596125
   43  flock -n 9
   44  python3 "$here/source-id.py" src > source.current
   45  diff -u "$here/src.id" source.current
   46  (cd oot && sha256sum --strict -c "$here/oot.sha256")
   47  make -s -C src O="$dest/out" olddefconfig
   48  (cd out && sha256sum --strict -c "$here/config.sha256")
   49  fw=$(sed -n 's/^CONFIG_EXTRA_FIRMWARE_DIR="\(.*\)"/\1/p' out/.config)
   53  debug_map="-fdebug-prefix-map=$dest/=/tb371fc/"
   54  # With the pinned pahole 1.22, parallel type collection reorders BTF.
   55  # Only the BTF pass is serial. Compile and link jobs still use all 12 slots.
   56  # arm64's compat vDSO uses a separate compiler command and ignores KCFLAGS.
   57  flags=(-j12 "KAFLAGS=$debug_map" "PAHOLE_FLAGS=--btf_gen_floats -j1"
   58         "CC_COMPAT=clang --target=arm-linux-gnueabi $debug_map")
   59  make -C src O="$dest/out" "${flags[@]}" KCFLAGS="-Werror $debug_map" \
   60      Image.gz modules 2>&1 | tee build.log
```

**aosp17/kernel/unified/release.sh**

```bash
   18  (cd "$build" && sha256sum --strict -c "$here/symvers.sha256")
   19  (cd "$build/out" && sha256sum --strict -c "$here/config.sha256")
   20  (cd "$build" && sha256sum --strict -c build.sha256 && sha256sum --quiet --strict -c modules.sha256)
   21  host=$(realpath "${AOSP_HOST_BIN:?set AOSP_HOST_BIN to out/host/linux-x86/bin}")
   22  (cd "$host" && sha256sum -c "$here/host.sha256")
   23  cmp "$here/src.id" "$build/source.current"
   24  mkdir "$dest"
   25  cd "$dest"
   26  python3 -B "$here/stage.py" "$build" modules
   27  python3 -B "$here/codecheck.py" modules
   28  bash "$here/../config-audit/gate.sh" "$build/out" modules/boot modules/vendor "$ids" gate --require-m3
   29  export PATH="$host:$PATH"
   30  mkdir boot
   31  (cd boot && python3 -B "$here/pack-boot.py" "$boot" "$build/out/arch/arm64/boot/Image.gz" "$dest/modules/boot")
```

## 请优先裁决

1. 四个模块如何按实际消费者风险与复刻差异排序？以一个模块为例，给出从 ELF、BTF、符号表、重定位、.cmd、预处理输入、补丁顺序到 Kbuild 源码的低成本归因流程。先确定是否语义差异，再处理归档元数据。
2. 设计一个无设备写入的反例，证明修改一个真实输入会被门禁发现，且不能靠更新 SHA 清单糊弄通过。如何识别宿主绝对路径、未声明环境变量、工具链或旧 out 泄漏？
3. 给出干净第三方验证者需要的最小三仓契约：内核、设备树和必要专有输入提取。区分同一工具链镜像内复现与真正独立清洁环境复现。明确何时可宣称编译可复刻、何时还缺实机复验。不要要求每次日常迭代都冷编整个系统。

## 请按这个格式交付

开头给一句裁定。接着只列两个最有区分力的假设、各自的关键反证。选下一轮唯一首选实验，写清不变量、要采的字段、时钟、通过和失败条件、如何还原。给最小原生改动位置及不应修改的层。资料请链接到明确版本的上游代码或提交，前提不符时说明。缺证直接标明，区分推测、代码事实与实机事实。控制在一页以内，避免泛泛排查清单。
