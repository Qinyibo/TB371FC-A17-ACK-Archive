set -eu
p=/mnt/aosp17/aosp17-qpr2-work
ls -ld "$p/.repo" "$p/device/lenovo/tb371fc" /var/tmp/tb371fc-sync-1207-build
ls -la "$p/device/lenovo/tb371fc/wifi"
find "$p/device/lenovo/tb371fc" -maxdepth 2 -name .git -print
grep -R -n -m 1 'failed to open vendor hal library' "$p/hardware/interfaces/wifi"
grep -nE 'debug.ld.app|debug.ld.all' "$p/bionic/linker/linker_logger.cpp"
file "$p/out/target/product/tb371fc/vendor/lib64/libwifi-hal-emu.so" 
