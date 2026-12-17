# TB371FC 197 · 真机暂停点

提交 532f499cae349c1bd54f4352406e8683f3b45cfa，exp/ack156-hardware-qualification。
193 的同一份诊断镜像经 recovery_a 启动，160 秒未回 Fastboot，CDC 0 字节，三台本机 ADB server 与 PnP 都未识别到测试设备。用户要求需要人工时停止上机。原 dtbo_a 已在 196 恢复并独立复核，boot_a 为 190，对应 recovery_a 仍为 193，机内 system/vendor 为 192 EROFS。
同机 Fastboot 重新可用后，先核对设备、槽位和电压，恢复 100 MiB 原 TWRP 并读回 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7。不要重复 196 或 197。
证据位于本目录及 evidence/android/ufs-native-197-device-state.txt。