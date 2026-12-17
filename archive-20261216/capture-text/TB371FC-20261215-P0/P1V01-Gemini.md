# TB371FC A17 P1V01 · 2026-12-15

本地提交 7d7103a07abdff3d2bb858f04b60af7102cbcad3。单一板级补丁在 v4l2_codec2 的 3eabef81d95df571c075a6007e56d41e1bcc4f86 上可直接执行 git apply。修正错误的 H.264 等级枚举预处理判断。内核实际枚举至 5.1，4K30 AVC 同一完整格式查询从 null 改为 c2.v4l2.avc.decoder。独立重编修前 3 个 ELF 与真机完全一致，修复增量 5 步。

只写 vendor_a，vendor-p1v01.img 109240320 字节，SHA-256 547869c07ba324d91a0952fc4c2462737cf28d7f860ef7cebe745d9c07d1ce12。默认选码和 6 组短 Surface 测试均通过。P1G01 修前 HEVC 4K30、60、120 采用循环合成片源，ImageReader 分别收到 1920、3600、7200 帧。不能据此推定 4K120 物理呈现。证据目录 D:/capture/TB371FC-20261215-P0/P1V01，后续单独检查切换尺寸的发布顺序与真实呈现。
