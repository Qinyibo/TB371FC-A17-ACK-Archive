set -euo pipefail
w=/mnt/d/capture/test-281-native-fast-persistent/dot-runtime-smoke-4
p=/mnt/d/capture/test-281-native-fast-persistent/dot-policy-live-3/runtime-fdt.dtb
node=/soc@0/remoteproc@17300000
for t in dtc fdtget fdtoverlay; do command -v "$t"; done
[ "$(fdtget "$p" "$node" status)" = disabled ]
fdtget -p "$p" "$node" > "$w/281-adsp-properties.txt"
for k in firmware-name memory-region power-domains; do
  printf '%s: ' "$k"
  fdtget "$p" "$node" "$k" || true
done
cat > "$w/adsp-enable-only.DIAGNOSTIC.dtso" <<'DTS'
/dts-v1/;
/plugin/;
/ {
    fragment@0 {
        target-path = "/soc@0/remoteproc@17300000";
        __overlay__ { status = "okay"; };
    };
};
DTS
dtc -@ -I dts -O dtb -o "$w/adsp-enable-only.DIAGNOSTIC.dtbo" "$w/adsp-enable-only.DIAGNOSTIC.dtso"
fdtoverlay -i "$p" -o "$w/281-runtime-adsp-only.OFFLINE.dtb" "$w/adsp-enable-only.DIAGNOSTIC.dtbo"
[ "$(fdtget "$w/281-runtime-adsp-only.OFFLINE.dtb" "$node" status)" = okay ]
dtc -q -s -I dtb -O dts "$p" > "$w/281-adsp-before.dts"
dtc -q -s -I dtb -O dts "$w/281-runtime-adsp-only.OFFLINE.dtb" > "$w/281-adsp-after.dts"
set +e
diff -u "$w/281-adsp-before.dts" "$w/281-adsp-after.dts" > "$w/281-adsp-only.diff"
rc=$?
set -e
[ "$rc" -eq 1 ]
[ "$(grep -c '^[+-][^+-]' "$w/281-adsp-only.diff")" -eq 2 ]
sha256sum "$w/adsp-enable-only.DIAGNOSTIC.dtbo" "$w/281-runtime-adsp-only.OFFLINE.dtb"
