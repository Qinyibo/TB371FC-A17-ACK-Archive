# TB371FC 2026-12-06 09:43:30（UTC+08:00）相机导入实测复现包

这是我方相机分支这一轮的归档，不是对方分支的原始构建包，也不是已通过相机验收的发布包。该轮开机、后摄芯片识别、CAMSS 媒体拓扑和 Android 相机枚举通过；Aperture 预览及 Camera2 JPEG 未通过，随后已回退四扬基线。

## 根目录

- boot_a.img：本轮实际启动的相机诊断镜像，经当轮 boot 分区验证。
- dtbo_a.img：本轮脚本只写 boot_a，未写 DTBO。此件是回退后从同一台平板 A 槽原分区只读导出，文件大小与 SHA-256 均同真机核对；不是对方提交的构建原件。
- vendor-ufs.raw：回退后从同一台平板 UFS super 映射出的 vendor_a 逻辑分区只读导出；大小和 SHA-256 同真机一致。只包含底层 EROFS vendor，不包含运行中的 /postinstall 或临时 camera.qcom.so 挂载。此件不是对方构建原件，也不是整个 super。
- Module.symvers：构建相机模块时使用的精确运行内核符号基线；相机模块补充符号表另存。
- SHA256SUMS：对目录内文件逐个校验（该清单自身除外）；请从包目录执行 sha256sum -c SHA256SUMS。

## 目录

- inputs/pack：同轮 boot v2 原始头页、精确 Image.gz、ramdisk、板级 DTB 及解包脚本。Image/ramdisk 从已验证的实测 boot 按头偏移提取，板级 DTB 与原打包输入逐字节吻合。分区镜像的剩余部分为零填充。
- inputs/modules：该轮手动加载的 CAMCC、CCI、S5K4H7 和 CAMSS 所依赖的全部已验证 .ko，及 camera-extended.symvers。
- inputs/userspace：这次实测临时加载的 camera.qcom.so 与一次性 Camera2 验证 APK。HAL 属于临时挂载，不写入 vendor；APK 无签名私钥，不含照片。
- evidence：原始 PowerShell 真机试验脚本、转录日志、引导镜像结构、模块清单。脚本中的路径是当轮电脑上的原路径，复现时先按本包结构改路径。请勿直接运行脚本或刷写未核对的分区。
- rollback：单独放置经验证的四扬基线及恢复配套。不是相机试验 boot。

该轮之后的新缓冲测试和源码改动不混入本包。未提供对方仓库外的未提交工作树、原始签名材料或原始 vendor/DTBO 生成目录。
