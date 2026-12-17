import wireless_events as w, shlex, datetime, time,json
from pathlib import Path
base=Path("Antutu01")
prev=json.loads((base/"live.jsonl").read_text().splitlines()[-1])
import selectors
limit=time.monotonic()+480
print("Listening for a verified device event")
with w.subscribe("track-devices-l") as sock, selectors.DefaultSelector() as sel:
 sel.register(sock,selectors.EVENT_READ)
 while time.monotonic()<limit:
  if not sel.select(max(0,limit-time.monotonic())):
   raise TimeoutError("no paired ADB device event in 8 minutes")
  w.exact(sock,int(w.exact(sock,4),16))
  dv=w.devices()
  if not dv:continue
  pair=w.endpoints(w.call('mdns','services'))
  target=w.SERIAL if w.SERIAL in dv else next((k for k in dv if pair and (k==pair[1] or k.split('.')[0]==pair[0])),None)
  if target:break
 else:raise TimeoutError("no matching transport")
known=w.identity(target)
print('verified',target==w.SERIAL,'wired',bool(pair),'advertised')
def read(cmd):
 return w.call('-s',target,'shell','-T','su 0 sh -c '+shlex.quote(cmd),timeout=10)
def save(name,cmd):
 result=read(cmd)
 with (base/name).open('x',encoding='utf8') as f:f.write(result+'\n')
 return result
def verify_time():
 now=datetime.datetime.now()
 raw=read('cat /proc/uptime;pidof system_server;pidof surfaceflinger;getprop sys.boot_completed;cat /sys/class/net/wlan0/operstate;getprop ro.boot.bootreason')
 print(raw)
 a=raw.splitlines()
 diff=(now-datetime.datetime.fromisoformat(prev['wall'])).total_seconds()-(float(a[0].split()[0])-prev['uptime'])
 print("clock difference s",round(diff,2))
 return abs(diff)<4 and a[1:3]==[prev['system'],prev['sf']]
same=verify_time()
print("matching uptime and processes",same)
if not same:raise RuntimeError("changed device session, no counter delta")
save("link-return.txt","cat /proc/uptime;dmesg |awk '$1==\"[\"&&$2+0>=1700 && /ath11k|wlan0:|wmi.*timeout|firmware crash|smmu|remoteproc.*crash|watchdog.*bark|msm_dpu.*err|venus.*(fail|error|timeout)|rcu.*stall/ {print substr($0,1,158)}' |grep -ivE 'audit|ssid|passphrase'|sed -E 's/([a-fA-F0-9]{2}:){5}[[:xdigit:]]{2}/AP/g;s/[[:digit:]]+\\.[[:digit:]]+\\.[[:digit:]]+\\.[[:digit:]]+/IP/g'|tail -44; echo wifi-events; logcat -b system -d -v monotonic -t 3000 -s WifiClientModeImpl WifiConnectivityManager WifiMonitor WifiService WifiNative AdbService AdbDebuggingManager |awk '$1+0>1710 {if(match($0,/NETWORK_DISCONNECTION_EVENT|NETWORK_CONNECTION_EVENT|DISCONNECTED|DISCONNECTING|NETWORK_NOT_FOUND_EVENT|NETWORK_RECONNECTION_EVENT|ASSOCIATION_REJECTION_EVENT|AUTHENTICATION_FAILURE_EVENT|onNetworkLost|CMD_DISCONNECT|NETWORK_STATE_CHANGED|onDisconnected|onConnected|setAdbEnabled|Wireless debugging disabled|Wifi is disabled/))print $1,substr($0,RSTART,RLENGTH)}'|tail -24;cat /proc/uptime")
save("live-end.txt","cat /proc/uptime;for p in /sys/devices/system/cpu/cpufreq/policy*/stats/time_in_state /sys/class/devfreq/3d00000.gpu/trans_stat;do if test -r \"$p\";then echo \"$p\";cat \"$p\";fi;done")
save("post-metrics.txt","cat /proc/uptime;dumpsys media.metrics|grep -F 'android.media.mediacodec.codec=c2.v4l2.'|grep -E 'avc.decoder|hevc.decoder'|tail -5 |awk '{gsub(/[,;() ]+/,\" \"); for(i=1;i<=NF;i++){if($i~/^android.media.mediacodec.(codec|latency|video|vencode|width|height|frame|color-format|rotation|output|err|priority|operating|render|drop|skip|duration|mime|hdr|low-latency)/) {gsub(/android.media.mediacodec./,\"\",$i);printf \"%s \",$i}}print \"\"}';cat /proc/uptime")
save("post-events.txt","cat /proc/uptime;logcat -b events -v monotonic -d -t 2100 -s wm_set_resumed_activity am_crash am_anr | grep -i 'antutu'|cut -c1-147 |tail -3;ps -A -o PID,STAT,TIME,NAME | grep -i 'antutu'|cut -c1-80;dmesg|grep -c 'TB371FC_SMMU cbndx=13';cat /proc/uptime")
print("CAPTURED")
