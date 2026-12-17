# TB371FC 227 · 无 TF 认证 ADB与屏幕

227 由原厂 bootloader 从 recovery_a 直接启动 ACK 6.18.65，system、vendor、misc 从机内 UFS 读取，metadata 和 FBE /data 仍在 RAM。ADB 保留 ro.adb.secure=1。在 USB 1d6b:0106 复合接口和 Windows 默认 ADB 后端取得已认证 shell。现场确认启动动画。R2 四次崩溃均来自 PhotonicModulator 中 ILights.setLightState 返回 -13。独立的 PDB EACCES 尚待后续定位。

R1 回 Fastboot 卡在 drm_atomic_helper_swap_state。核对启动 ID、完整栈和 97 个实体节点只读后，通过认证 ADB 向这一等待任务发送 TERM，随后回同机 Fastboot。R2 在保护期限后自行返回。两轮最后都恢复原 TWRP 和 vendor 并核对整块哈希。

镜像 D:/capture/test-227-ack-return-adb/test-227.img，SHA-256 15195443f3be3f950b74211d329547277478921ea24cc7e66e40ab7ecc9dff69。核心证据在 research branch 4cf496f。下一步依赖 Android 命名空间中 KTZ8866 和背光路径的直接读回。