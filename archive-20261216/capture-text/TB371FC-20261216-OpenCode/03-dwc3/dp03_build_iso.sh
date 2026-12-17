#!/bin/bash
set -euo pipefail
CLEAN=/mnt/aosp17/tb371fc-p0-clock-1215/align01/clean
ISO=/mnt/aosp17/tb371fc-p0-clock-1215/dwc3-iso-1216
MNT=$ISO/mnt
CAP=/mnt/d/capture/TB371FC-20261216-OpenCode/03-dwc3
PATCH=$CAP/dwc3-ep0-diagnostic.patch
export PATH=/mnt/aosp17/aosp17-qpr2-work/prebuilts/clang/host/linux-x86/clang-r596125/bin:$PATH

ORIG_SHA=$(sha256sum "$CLEAN/src/drivers/usb/dwc3/gadget.c" | cut -d' ' -f1)
ORIG_OBJ=$(sha256sum "$CLEAN/out/drivers/usb/dwc3/gadget.o" 2>/dev/null | cut -d' ' -f1 || true)
echo "ORIG_SRC_SHA=$ORIG_SHA"
echo "ORIG_OBJ_SHA=$ORIG_OBJ"

umount -l "$MNT" 2>/dev/null || true
rm -rf "$ISO"
mkdir -p "$ISO/upper" "$ISO/work" "$MNT"
mount -t overlay overlay -o "lowerdir=$CLEAN,upperdir=$ISO/upper,workdir=$ISO/work" "$MNT"
cleanup() { umount "$MNT" 2>/dev/null || umount -l "$MNT" 2>/dev/null || true; }
trap cleanup EXIT
test "$(findmnt -n -o FSTYPE -T "$MNT")" = overlay
echo "=== PATCH DRY RUN"
patch --batch --forward --fuzz=0 --dry-run -p1 -d "$MNT/src" < "$PATCH"
echo "=== PATCH APPLY"
patch --batch --forward --fuzz=0 -p1 -d "$MNT/src" < "$PATCH"

echo "=== DWC3 GADGET BUILD"
cd "$MNT"
make -C src O="$MNT/out" -j8 ARCH=arm64 LLVM=1 \
  KBUILD_BUILD_TIMESTAMP="Fri Dec 11 12:34:53 CST 2026" KBUILD_BUILD_VERSION=4 KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=builder \
  SOURCE_DATE_EPOCH=1796963693 \
  KAFLAGS="-fdebug-prefix-map=$MNT/=/tb371fc/" \
  PAHOLE_FLAGS="--btf_gen_floats -j1" \
  "CC_COMPAT=clang --target=arm-linux-gnueabi -fdebug-prefix-map=$MNT/=/tb371fc/" \
  KCFLAGS="-Werror -fdebug-prefix-map=$MNT/=/tb371fc/" \
  drivers/usb/dwc3/gadget.o > "$CAP/build-dwc3-iso.log" 2>&1 || { tail -100 "$CAP/build-dwc3-iso.log"; exit 1; }
tail -30 "$CAP/build-dwc3-iso.log"
echo "=== ARTIFACTS"
ls -l "$ISO/upper/out/drivers/usb/dwc3/gadget.o"
sha256sum "$ISO/upper/out/drivers/usb/dwc3/gadget.o" | tee "$CAP/built-dwc3-gadget-obj.sha256"
cp "$ISO/upper/out/drivers/usb/dwc3/gadget.o" "$CAP/gadget.o.candidate"
cp "$ISO/upper/src/drivers/usb/dwc3/gadget.c" "$CAP/gadget.c.candidate"
echo "=== ORIGINAL UNCHANGED CHECK"
NEW_ORIG_SHA=$(sha256sum "$CLEAN/src/drivers/usb/dwc3/gadget.c" | cut -d' ' -f1)
NEW_ORIG_OBJ=$(sha256sum "$CLEAN/out/drivers/usb/dwc3/gadget.o" 2>/dev/null | cut -d' ' -f1 || true)
echo "ORIG_SRC_UNCHANGED=$([ "$ORIG_SHA" = "$NEW_ORIG_SHA" ] && echo yes || echo NO)"
echo "ORIG_OBJ_UNCHANGED=$([ "$ORIG_OBJ" = "$NEW_ORIG_OBJ" ] && echo yes || echo NO)"
test "$ORIG_SHA" = "$NEW_ORIG_SHA"
test "$ORIG_OBJ" = "$NEW_ORIG_OBJ"
