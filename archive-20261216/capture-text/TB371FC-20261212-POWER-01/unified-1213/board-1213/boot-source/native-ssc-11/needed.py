from pathlib import Path
import csv
import subprocess
p=Path(__file__).resolve().parent
data=list(csv.DictReader((p/'vendor.elf.tsv').open(),delimiter='\t'))
present={Path(line['path']).name for line in data}
deps={n for row in data for n in row['needed'].split(',') if n}
system=subprocess.check_output(['D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell','ls -1 /system/lib64/ /apex/com.android.runtime/lib64/bionic/'],text=True).splitlines()
print('nonvendor:',sorted(deps-present))
print('missing:',sorted(deps-present-set(system)))
