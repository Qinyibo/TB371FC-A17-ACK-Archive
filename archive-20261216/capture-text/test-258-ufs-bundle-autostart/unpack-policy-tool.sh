set -eu
cd "$(mktemp -d /var/tmp/tb371fc-secilc.XXXXXX)"
dpkg-deb -x /mnt/d/capture/test-258-ufs-bundle-autostart/secilc_3.5-1_amd64.deb tool
ldd tool/usr/bin/secilc
tool/usr/bin/secilc --help | head -25
printf '%s\n' "$PWD" > /mnt/d/capture/test-258-ufs-bundle-autostart/secilc-work-path