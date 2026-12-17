from pathlib import Path
import csv,subprocess,re
rows=list(csv.reader(Path('m6-config/c208-pending-contexts.tsv').read_text().splitlines(),delimiter='\t'))
assert len(rows)==59
names=sorted(set(row[0] for row in rows))
assert all(re.fullmatch(r'[\w.-]+',name) for name in names)
adb=[r'D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell','sh','-s']
script="""set -eu
boot=$(cat /proc/sys/kernel/random/boot_id)
echo "$boot"
for name in @names@; do
    status=$(getprop init.svc.$name)
    if [ "$status" = running ]; then
        pid=$(getprop init.svc_debug_pid.$name)
        test -n "$pid"
        path=$(readlink -f "/proc/$pid/exe")
        label=$(cat "/proc/$pid/attr/current")
        hash=$(sha256sum "/proc/$pid/exe")
        test "$pid" = "$(getprop init.svc_debug_pid.$name)"
        printf '%s\\t%s\\t%s\\t%s\\t%s\\t%s\\n' "$name" "$status" "$pid" "$path" "$label" "${hash%% *}"
    else
        printf '%s\\t%s\\n' "$name" "$status"
    fi
done
test "$boot" = "$(cat /proc/sys/kernel/random/boot_id)"
echo "$boot"
""".replace('@names@',' '.join(names))
out=subprocess.run(adb,input=script.encode(),stdout=subprocess.PIPE,check=True,timeout=35).stdout.decode().replace('\0','').splitlines()
assert out[0]==out[-1]=='e6685a1e-6bb1-4990-ba84-d12f71deb861'
assert len(out)==len(names)+2
print(out[0],len(names),sum('\trunning\t' in l for l in out))
Path('m6-config/c208-real-pids.tsv').write_text('\n'.join(out[1:-1])+'\n',encoding='utf8')