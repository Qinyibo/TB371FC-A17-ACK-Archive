# TB371FC SOC01

d0d87b1ee816d9dd9aa73dba2d90919d9c856f4f。Vendor 新增两条 Android 标准 SoC 属性，保留 spinel/kona。应用 API 实测从 unknown 变为 Qualcomm / SM8250-AC。vendor-soc01.img 109252608 B SHA-256 3796920f2949260da7b3cfe7763cd1fbc5fc0ede5766369f62dd27dda9fe1d84。115 模块、VINTF 通过，A 槽成功重试 6。启动初期有 NoSwapUsage 和 cgroup 提示，待独立定位。证据 D:/capture/TB371FC-20261215-P0/Prime01/。后续另有 USB 断流及重连后传感器异常，不能仅凭时间推定是 SoC 修改所致。
