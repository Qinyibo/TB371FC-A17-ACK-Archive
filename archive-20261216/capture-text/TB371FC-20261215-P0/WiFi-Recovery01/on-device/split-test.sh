set -euo pipefail
cd "$WR"
export PATH="$KTOOLS"
dest=$1
n=$2
p=drivers/net/wireless/ath/ath11k
mkdir -p "$n"/{upper,lower,work}
mount --bind "$dest" "$n/lower"
mount -o remount,ro,bind "$n/lower"
mount -t overlay overlay -o "lowerdir=$SRA/$3/upper:$WR/$n/lower,upperdir=$WR/$n/upper,workdir=$WR/$n/work" "$dest"
test "$(findmnt -n -o FSTYPE -T "$dest")" = overlay
cd "$dest"
cmp "$SRA/aosp17/kernel/unified/src.id" source.current
(cd out && sha256sum -c --strict "$U/config.sha256")
sha256sum -c --strict "$U/symvers.sha256"
patch --batch --forward --fuzz=0 -d src -p1 < "$WR/01-radio.patch"
patch --batch --forward --fuzz=0 -d src -p1 < "$WR/02-cooling.patch"
for f in core.c;do cmp "src/$p/$f" "$WR/$f";done
source <(sed -n '14,18p' "$U/build.sh")
source <(sed -n '/^debug_map=/,/^       "CC_COMPAT=/p' "$U/build.sh")
make -C src O="$dest/out" "${flags[@]}" KCFLAGS="-Werror $debug_map" modules
for f in ath11k ath11k_pci ath11k_ahb; do
 llvm-strip --strip-debug -o "$WR/$n/$f.ko" "out/$p/$f.ko"
 sha256sum "out/$p/$f.ko" "$WR/$n/$f.ko"
done
diff -u "$WR/$n/lower/out/Module.symvers" out/Module.symvers > "$WR/$n/abi.diff"
sha256sum --strict -c "$U/symvers.sha256"
