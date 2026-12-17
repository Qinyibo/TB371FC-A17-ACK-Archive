# Release 资产清单 · `images-20261216`

Git 单文件上限 100MiB，故 >100MiB 的关键镜像与超大文本日志以 GitHub Release 资产存放，仓库内以 `manifests/release-assets.csv` 为机读权威清单（资产名、字节数、完整 SHA256、本机来源路径、用途）。下载后先核 SHA256 再使用。核心资产先传，扩展资产随后补传（同一 Release 追加资产或新 Release `rollback-20261216`，以仓库 Releases 页为准）。

## 核心资产（复现当前已验状态必需）

| 资产名 | 字节数 | SHA256 | 用途 |
| --- | --- | --- | --- |
| `vendor-pno01.img` | 110,534,656 | `a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c` | PNO01，已验 vendor_a |
| `system-media32.img` | 1,330,266,112 | `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf` | MEDIA32，已验 system_a |
| `system-rc9.raw` | 1,328,943,104 | `9523823499aef5ada4ca084294a2984e904ae7a66321f289e1b0fe5b28fac3d0` | RC9 回退基线（MEDIA32 回滚） |
| `vendor-chg02.img` | 110,538,752 | 见 `manifests/release-assets.csv`（节选 `af8ed7c3...`） | CHG02 候选，未刷写（#09） |
| `boot_a-twrp-staged.img` | 100,663,296 | `2ad3236b26ae326c9eb1913dd260ca4c67b56af4caa35213f58c614f9ec9f95e` | TWRP staged boot_a（历史回退参考） |

## 扩展资产（回退与历史完整性）

| 资产名 | 字节数 | SHA256 | 用途 |
| --- | --- | --- | --- |
| `system-rc9-sparse.img` | 1,328,939,304 | `c12a1eeb52e1c08812965482323e99ac7927c8a915364eea40f5dce832d199b5` | RC9 sparse 回退 |
| `vendor_a-twrp-staged.raw` | 899,739,648 | `356598aefb97b676ae1627a3c72874f96668692be429b8981b8e5ae578651e9d` | TWRP staged vendor_a 原始转储 |
| `vendor_a_labeled-rc9.raw` | 553,447,424 | 见 `manifests/release-assets.csv` 追加行 | RC9 vendor_a_labeled 回退参考 |
| `android-logcat.txt`（test-179） | 约 189 MB | 见 `manifests/release-assets.csv` | 唯一 >95MiB 文本日志（`capture-text` 中以清单代替本体，来源 `test-179-ack-ufs-rollback-live/android-logcat.txt`） |

## Git 内镜像（<100MiB，无需下载 Release）

- `images/boot-qmp01/boot-qmp01.img` — QMP01，已验 boot_a（31,657,984 B，`3a376b41...388e6`）。
- `images/boot-kb01/boot-kb01.img` — KB01，QMP01 回退基线 boot_a（31,657,984 B，`12738a66...7bd`）——**仍缺，未在 Git/Release，待重建或旧备份找回**。
- `images/boot-lpm02/boot-lpm02.img` — LPM02 候选，未刷写（31,657,984 B，`75fe5ffe...` 节选）。
- `images/device-20261217/dtbo_a.img` — 2026-12-17 平板当前 dtbo_a（25,165,824 B，`c1000d95...d372`）；历史 TWRP staged dtbo_a（`b376a4e8...6056`）仍未入 Git/Release。
- `images/device-20261217/vbmeta_a.img` / `vbmeta_system_a.img` — 当前 A 槽 vbmeta 小分区备份。

完整哈希以 `manifests/images-sha256.csv` 为准。刷写顺序、门禁与回退命令见 `01-upgrade-process/FLASH-AND-ROLLBACK.md`。


## 2026-12-17 TWRP 只读设备备份（Release `device-20261217`）

来源：TWRP 3.7.1_12-0，<DEVICE-SERIAL>，A 槽；只读回拷，未触碰 `/data` 或 `/metadata` 密钥。详见 `manifests/device-20261217.csv`。

| 资产/Git 文件 | 字节数 | SHA256 | 说明 |
| --- | --- | --- | --- |
| `device-20261217/boot_a-full-raw.img`（Release） | 100,663,296 | `399aab80788b79819c22a585c89070b27b264c5d6d547c33770566bb42abfcca` | boot_a 整分区；前 31,657,984 B = QMP01 (`3a376b41...388e6`，Git `images/boot-qmp01/boot-qmp01.img`) |
| `device-20261217/recovery_a.img`（Release） | 104,857,600 | `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7` | TWRP 3.7.1_12-0，与原厂备份哈希一致 |
| `device-20261217/vendor_a.mapper.raw`（Release） | 580,661,248 | `0bde7cbcd4008cdf3ae6988af084fac0df938c97cb1b37237bba28d19040a621` | dm-4 整映射；前 110,534,656 B = PNO01 (`a3e011a7...874c`，Release `vendor-pno01.img`) |
| `images/device-20261217/dtbo_a.img`（Git） | 25,165,824 | `c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372` | 当前设备 dtbo_a |
| `images/device-20261217/vbmeta_a.img`（Git） | 65,536 | `5faf802f3d821512505c42a9fa0dba5b969f135fd5ec3bf6686e8448e741a169` | 当前 vbmeta_a |
| `images/device-20261217/vbmeta_system_a.img`（Git） | 65,536 | `848f04a7cf01cbfc68640ece4895e1aa00c6ba5cbf385c81b395f51da0829fef` | 当前 vbmeta_system_a |
| system_a（未重复上传） | 1,330,266,112 | `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf` | 与 `images-20261216/system-media32.img` 一致 |
