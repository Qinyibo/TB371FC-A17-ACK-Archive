#!/usr/bin/env bash
set -euo pipefail
sources=$(cd "$(dirname "$0")" && pwd)
parent=${1:?supply run directory containing native-test-008 and Image-023}
cd "$parent"
mkdir native-test-009
cd native-test-009
cp ../native-test-008/{build-native-023.sh,sparse.c,fstab.first,transport.sizes,transport.sha256,images.sha256} .
cp ../native-test-008/{start-native.sh,guard.c} .
patch -p1 < "$sources/test-009.patch"
# The historical packer generates test-008's guard from its predecessor.
# Use the reviewed source for this candidate instead.
sed -i "/^Path('guard.c').write_text(guard)$/d" build-native-023.sh
bash build-native-023.sh
