set -euo pipefail
dest="$1"
n="$2"
p=pps/tb371fc_smb1396_pps
cd "$QF"
mkdir "$n"
mkdir "$n"/{raw,up,work}
mount --bind "$dest" "$n/raw"
mount -o remount,ro,bind "$n/raw"
mount -t overlay overlay -o "lowerdir=$QF/$n/raw,upperdir=$QF/$n/up,workdir=$QF/$n/work" "$dest"
test "$(findmnt -n -o FSTYPE -T "$dest")" = overlay
cd "$dest"
cmp source.current "$U/src.id"
(cd out;sha256sum --strict -c "$U/config.sha256")
sha256sum --strict -c "$U/symvers.sha256"
cmp "oot/$p.c" "$QF/original.c"
(cd oot;sha256sum --quiet --strict -c "$U/oot.sha256")
cp "$QF/new.c" "oot/$p.c"
source <(sed -n '14,18p' "$U/build.sh")
source <(sed -n '/^debug_map=/,/^       "CC_COMPAT=/p' "$U/build.sh")
make -C src O="$dest/out" M="$dest/oot" "${flags[@]}" KCFLAGS="-Werror $debug_map -fmacro-prefix-map=$dest/src/=" modules
sha256sum --strict -c "$U/symvers.sha256"
llvm-strip --strip-debug -o "$QF/$n/pps.ko" "oot/$p.ko"
sha256sum "$QF/$n/pps.ko"
