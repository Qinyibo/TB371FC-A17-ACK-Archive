# TB371FC A17 P1V02 · 2026-12-15

本地 504679cff55c3289bb7a091252dd65e6f64bef0a，承接 7d7103a07abdff3d2bb858f04b60af7102cbcad3。尺寸只在配置成功、无失败项、回读一致后发布和缓存。flush 和 stop 重置。常规双向切换修前也能通过，本次未向系统解码服务注入 config 失败。

仅 vendor_a，vendor-p1v02.img 109244416 B，SHA-256 c51616d970894673f949c685c263bb7ce0a814c9a1c33af6e6bf391197db2dab。回读一致，VINTF COMPATIBLE，115 个模块 ID 相符，0 unlabeled。A 槽启动成功，重试 6，SELinux 保持 Permissive。

同机通过 H.264 和 HEVC 288/288 像素哈希，Surface 跳转重开 600 帧，HEVC 1080p、4K、1080p、1080p 四阶段 144 帧。合成测试片循环 60 秒，4K60 默认选 Venus，屏幕图层有 3600 次呈现回调，整屏 FrameTimeline 中间 56.6 秒 60.034 fps，9 个间隔超过 25 ms。4K120 仅 ImageReader 收到 7200 帧。无实体目视、真实流媒体音画同步、HDR 或 120 fps 上屏结论。电量 50%，设备熄屏，Venus 已休眠。

证据 D:/capture/TB371FC-20261215-P0/P1V01 下的 drc-post.log、post、screen60b.log、screen-summary.csv、final-u120.log。回退命令在上级 P1V02-ROLLBACK.txt。当前优先日常功能，下一步验证充电协议与电池净功率，用户在场后再实测 B 站 1080p 切 4K。
