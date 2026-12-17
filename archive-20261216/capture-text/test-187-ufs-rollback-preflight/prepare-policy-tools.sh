#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-187-ufs-rollback-preflight
work=$(mktemp -d /var/tmp/tb371fc-native-policy-tools.XXXXXX)
cd "$work"
apt-cache policy secilc python3-setools setools
apt-get download secilc python3-setools setools
for deb in ./*.deb; do
    sha256sum "$deb"
    dpkg-deb -x "$deb" "$work/tools"
done
"$work/tools/usr/bin/secilc" --help | sed -n '1,16p'
ldd "$work/tools/usr/bin/secilc"
printf '%s\n' "$work/tools" > "$dst/policy-tools-path.txt"
