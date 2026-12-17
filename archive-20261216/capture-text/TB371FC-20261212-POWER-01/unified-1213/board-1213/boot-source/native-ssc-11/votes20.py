from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from gate2 import run
boot=run('shell','cat /proc/sys/kernel/random/boot_id')
out=run('shell','dmesg |grep -E "0x100f4|qcom-q6afe .*vote|33c0000.pinctrl|TB371FC_QS_CARD|adsp.b[0-9].*-2|QS_INDEX_OK|remote processor (adsp|slpi) is now up"')
print(out)
with open('vote-'+boot+'.txt','x') as f:print(out,file=f)
