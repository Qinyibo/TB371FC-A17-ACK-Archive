# Source contract for ACK 6.18.65. Check only cleanup ownership, not runtime liveness.
import os, hashlib
from pathlib import Path
src=Path(os.environ["K"])/"drivers/net/wireless/ath/ath11k"
before=(src/"core.c").read_text()
fixed=Path("core.c").read_text()
def section(text,fn):
 return text.split(" "+fn+"(struct ath11k_base *ab",1)[1].split("\n}",1)[0]
affected={
'ath11k_core_pdev_create':['ath11k_thermal_unregister','ath11k_mac_unregister','ath11k_debugfs_pdev_destroy'],
'ath11k_core_start':['ath11k_mac_destroy'],
'ath11k_core_qmi_firmware_ready':['ath11k_mac_destroy']}
def check(text):
 errors=[]
 for fn,calls in affected.items():
  block=section(text,fn)
  for call in calls:
   if block.count(call+"(ab);")!=1 or '\tif (!test_bit(ATH11K_FLAG_REGISTERED, &ab->dev_flags))\n\t\t'+call+'(ab);' not in block:
    errors.append(fn+"/"+call)
  assert "return ret;" in block
 if 'ath11k_thermal_unregister(ab);' in section(text,'ath11k_core_reconfigure_on_crash'):
  errors.append('unregister on crash')
 for fn in ['ath11k_core_pdev_destroy','ath11k_core_deinit']:
  assert section(text,fn)==section(before,fn)
 for f,fn in [('thermal.c','ath11k_thermal_register'),('mac.c','ath11k_mac_register'),('mac.c','ath11k_mac_allocate'),('debugfs.c','ath11k_debugfs_pdev_create')]:
  assert 'if (test_bit(ATH11K_FLAG_REGISTERED, &ab->dev_flags))\n\t\treturn 0;' in section((src/f).read_text(),fn)
 return errors
assert len(check(before))==6
assert not check(fixed)
for fn,calls in affected.items():
 for call in calls:
  a=section(fixed,fn)
  b=a.replace('if (!test_bit(ATH11K_FLAG_REGISTERED, &ab->dev_flags))\n\t\t'+call+'(ab);',call+'(ab);')
  assert check(fixed.replace(a,b))==[fn+'/'+call]
assert check(fixed.replace(section(fixed,'ath11k_core_reconfigure_on_crash'),section(before,'ath11k_core_reconfigure_on_crash')))==['unregister on crash']
print("PASS original 6 inconsistencies; candidate 0; each of 6 reversions rejected; normal teardown unchanged")
