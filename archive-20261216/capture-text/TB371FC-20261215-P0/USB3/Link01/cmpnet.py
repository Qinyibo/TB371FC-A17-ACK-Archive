from pathlib import Path
s=Path('wow.py').read_text()
a=s.index('def station():')
b=s.index('def status():')
s=s[:a]+r'''def station(phase):
 link=sh('iw dev wlan0 link')
 ipdata=sh('ip -o -4 addr show wlan0')
 addr=re.findall(r'\binet ([\d.]+/\d+)',ipdata)
 stamp=sh("iw dev wlan0 station dump | grep -F 'associated at [boottime]'")
 record('assoc-'+phase,stamp)
 assert len(addr)==1 and stamp and link.startswith('Connected to ')
 return (link.splitlines()[0],addr[0],stamp)
'''+s[b:]
s=s.replace('orig=station()', 'orig=station("pre")').replace('same=station()==orig','same=station("post")==orig')
s=s.replace("print('WOW-PASS',run)","""print('WIFI-VERIFIED',run)
assert task.returncode==0, 'the timer probe did not complete cleanly'
print('WOW-PASS',run)""")
Path('wow2.py').write_text(s)
