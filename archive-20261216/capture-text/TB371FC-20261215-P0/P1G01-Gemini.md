# TB371FC A17 P1G01 · 2026-12-15

本地提交 3fbe3aa6f4ab636d598d7747226da28d69edf443。机主将日常桌面暂以 80–90 分可用为目标。P0B04 先保留，避免为小幅收益重写合成器或内核同步。

- Vendor 从 P0B04 增量生成。只增加一条板级属性和三份 AOSP XML。Android 显示 GLES 3.2、Vulkan 1.3 / level 1 / compute 0，六个 has-feature 边界结果正确。Jelly、Launcher3 为 64 位，加载 Turnip 并以 Skia Vulkan 渲染。vkjson 刷前后相同。不宣称性能提升或全树冷编。
- TWRP 和 Android 回读 vendor-p1g01.img 109240320 B SHA-256 1dc07945841f2e4b434c594097164c2aa3fa823327a8eb0a8013228173995522。只写 vendor_a，A 槽成功且重试 6，VINTF COMPATIBLE，115 模块、6622 导入匹配，0 unlabeled。Permissive 保留。
- 证据 D:/capture/TB371FC-20261215-P0/P1G01/ 与同级 p1g01-flash.log、p1g01accepted.jsonl、g01r、g01s、P1G01-ROLLBACK.txt。多任务 8/166，横滑 16/240，各三次。未验普通游戏长稳和商店。Android 15/16/17 Vulkan Profile 未过。不为追新版本号换驱动。后续优先实用视频解码和功耗，等外设再验充电。
