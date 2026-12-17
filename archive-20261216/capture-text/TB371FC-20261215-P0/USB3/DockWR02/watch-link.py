"""Observe a single session. Only the previously paired Android TLS transport is eligible."""
from pathlib import Path
import datetime,subprocess,sys,shlex,os
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'Link01'))
import wireless_events as w
pair=w.endpoints(w.call('mdns','services'))
if not pair:raise RuntimeError('Paired TLS not advertised')
guid,addr=pair
devs=w.devices()
link=next(k for k in devs if k==addr or k.split('.')[0]==guid)
ident=w.verify(link,w.identity(w.SERIAL) if w.SERIAL in devs else None)
cmd=r"""set -eo pipefail
cat /proc/uptime
timeout 360 dmesg -w | awk '
/avc:|audit:|serial|[Mm][Aa][Cc] address|[Ss][Ss][Ii][Dd]|cookie|Bluetooth:|IP address/ {next}
/(qcom,pmic-typec|pm8150b|ps5169|fsa4480|dwc3 |xhci-hcd|DWC3 |usb [0-9]+-|USB disconnect|UDC core|typec |tcpm |qcom-qmp-combo|msm_dp|msm_dpu|displayport|DP-1|drm.*[Hh][Pp][Dd]|drm.*[Ee][Rr][Rr]|[Pp]anic|[Oo]ops|BUG:|WARNING:|[Ll]ockup|watchdog|Call trace|registers:|pc :|lr :|reboot:|Restarting system|PM: suspend|Fatal exception| [a-zA-Z0-9_]+[+]0x[0-9a-f]+\/0x)/ {
 print substr($0,1,220);fflush()
}'"""
out=Path(__file__).resolve().parent/('link-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.log')
with out.open('xb',buffering=0) as fp:
 p=subprocess.Popen([w.ADB,'-s',link,'shell','-T','su 0 sh -c '+shlex.quote(cmd)],stdout=fp,stderr=subprocess.PIPE)
 try:
  err=p.communicate(timeout=380)[1]
 except subprocess.TimeoutExpired:
  p.kill()
  p.wait()
  raise
 print('exit',p.returncode,out.name,out.stat().st_size)
 if p.returncode not in (0,124):raise RuntimeError('Kernel stream stopped: '+err[-140:].decode(errors='replace'))
 if w.identity(link)!=ident:raise RuntimeError('Target rebooted')
