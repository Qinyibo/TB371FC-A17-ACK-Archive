#!/bin/bash
set -euo pipefail
CLEAN=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean
ISO=/mnt/aosp17/tb371fc-p0-clock-1215/pps-skip-v2-iso-1216
MNT=$ISO/mnt
CAP=/mnt/d/capture/TB371FC-20261216-OpenCode/10-charge
PATCH=$CAP/pps-skip-hw-when-disabled-v2.patch
BASE=/mnt/d/capture/TB371FC-20261215-P0/PPS-Feedback01/new.c
export PATH=/mnt/aosp17/aosp17-qpr2-work/prebuilts/clang/host/linux-x86/clang-r596125/bin:$PATH

ORIG_SHA=$(sha256sum "$CLEAN/oot/pps/tb371fc_smb1396_pps.c" | cut -d' ' -f1)
ORIG_KO=$(sha256sum "$CLEAN/oot/pps/tb371fc_smb1396_pps.ko" | cut -d' ' -f1)
echo "ORIG_OOT_SRC_SHA=$ORIG_SHA"
echo "ORIG_OOT_KO_SHA=$ORIG_KO"
echo "BASE_NEW_C_SHA=$(sha256sum "$BASE" | cut -d' ' -f1)"

umount -l "$MNT" 2>/dev/null || true
rm -rf "$ISO"
mkdir -p "$ISO/upper" "$ISO/work" "$MNT"
mount -t overlay overlay -o "lowerdir=$CLEAN,upperdir=$ISO/upper,workdir=$ISO/work" "$MNT"
cleanup() { umount "$MNT" 2>/dev/null || umount -l "$MNT" 2>/dev/null || true; }
trap cleanup EXIT
test "$(findmnt -n -o FSTYPE -T "$MNT")" = overlay

cp "$BASE" "$MNT/oot/pps/tb371fc_smb1396_pps.c"
echo "=== PATCH DRY RUN"
patch --batch --forward --fuzz=0 --dry-run -p1 -d "$MNT/oot" < "$PATCH"
echo "=== PATCH APPLY"
patch --batch --forward --fuzz=0 -p1 -d "$MNT/oot" < "$PATCH"
cmp "$MNT/oot/pps/tb371fc_smb1396_pps.c" "$CAP/tb371fc_smb1396_pps.c.v2"
echo "PATCHED_MATCHES_V2=yes"
sha256sum "$MNT/oot/pps/tb371fc_smb1396_pps.c"

echo "=== BUILD OOT PPS MODULE"
cd "$MNT"
make -C src O="$MNT/out" M="$MNT/oot" -j8 ARCH=arm64 LLVM=1 \
  KBUILD_BUILD_TIMESTAMP="Fri Dec 11 12:34:53 CST 2026" KBUILD_BUILD_VERSION=4 KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=builder \
  SOURCE_DATE_EPOCH=1796963693 \
  KCFLAGS="-Werror" \
  modules > "$CAP/build-pps-skip-v2-iso.log" 2>&1 || { tail -100 "$CAP/build-pps-skip-v2-iso.log"; exit 1; }
tail -30 "$CAP/build-pps-skip-v2-iso.log"

echo "=== ARTIFACTS"
ls -l "$ISO/upper/oot/pps/tb371fc_smb1396_pps.ko"
sha256sum "$ISO/upper/oot/pps/tb371fc_smb1396_pps.ko" | tee "$CAP/built-pps-skip-v2-ko.sha256"
cp "$ISO/upper/oot/pps/tb371fc_smb1396_pps.ko" "$CAP/tb371fc_smb1396_pps.ko.v2.candidate"
cp "$ISO/upper/oot/pps/tb371fc_smb1396_pps.c" "$CAP/tb371fc_smb1396_pps.c.v2.candidate"

echo "=== ORIGINAL UNCHANGED CHECK"
NEW_ORIG_SHA=$(sha256sum "$CLEAN/oot/pps/tb371fc_smb1396_pps.c" | cut -d' ' -f1)
NEW_ORIG_KO=$(sha256sum "$CLEAN/oot/pps/tb371fc_smb1396_pps.ko" | cut -d' ' -f1)
echo "ORIG_OOT_SRC_UNCHANGED=$([ "$ORIG_SHA" = "$NEW_ORIG_SHA" ] && echo yes || echo NO)"
echo "ORIG_OOT_KO_UNCHANGED=$([ "$ORIG_KO" = "$NEW_ORIG_KO" ] && echo yes || echo NO)"
test "$ORIG_SHA" = "$NEW_ORIG_SHA"
test "$ORIG_KO" = "$NEW_ORIG_KO"
