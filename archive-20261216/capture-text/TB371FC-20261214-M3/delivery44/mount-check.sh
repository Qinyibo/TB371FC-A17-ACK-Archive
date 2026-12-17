#!/usr/bin/env bash
set -euo pipefail
cd "$t44"
(cd "$n/real21"; sha256sum --quiet --strict -c "$l44/active-vintf.sha256")
mkdir -p base wireless next
for image in base wireless next; do
 case "$image" in
  base) raw="$old"; cfg="$ud/base01/out/.config" ;;
  wireless) raw="$wl/vendor.raw"; cfg="$ud/base01/out/.config" ;;
  next) raw="$nv23/vendor.raw"; cfg="$ko/.config" ;;
 esac
 test "$(stat -c %s "$raw")" -le 580661248
 mount -t erofs -o ro,loop,nodev,nosuid,noexec "$raw" "$image"
 diff -qr "$image/etc/vintf" "$n/real21/vendor/etc/vintf"
 mount --bind "$image" "$n/real21/vendor"
 bash "$up/check-c208-vintf.sh" "$n/real21" "$cfg" > "$t44/$image-vintf.log" 2>&1
 umount "$n/real21/vendor"
 printf '%s: ' "$image"; tail -1 "$t44/$image-vintf.log"
done
python3 -B "$l44/delta.py"
python3 -B "$l44/boot-delta.py"
for image in base wireless next; do
  case "$image" in
    base|wireless) release="$t44/boot20" ;;
    next) release="$job/release" ;;
  esac
  echo "Trigger-only check: $image"
  python3 -B "$t44/staged/kernel/unified/check-vendor.py" "$image" "$release"
done
echo "Pending source WLAN firmware and ABI checks"
python3 -B "$up/check-vendor.py" wireless "$t44/boot20"
python3 -B "$up/check-vendor.py" next "$job/release"
for path in next wireless base; do umount "$path"; done
