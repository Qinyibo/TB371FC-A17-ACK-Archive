set -euo pipefail
cd "$(mktemp -d /var/tmp/tb371fc-secilc.XXXXXX)"
apt download secilc
dpkg-deb -x secilc_*.deb tool
ldd tool/usr/bin/secilc
tool/usr/bin/secilc --help | head -25
printf '%s\n' "$PWD" > /mnt/d/capture/test-258-ufs-bundle-autostart/secilc-work-path