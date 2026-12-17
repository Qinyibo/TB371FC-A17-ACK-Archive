"""Validate only two system files and their permissions. Does not produce a flashable image."""
import sys
from pathlib import Path
from hashlib import sha256
prop,init,settings,rc,policy,live=map(Path,sys.argv[1:])
props=prop.read_text().splitlines()
expected=[v.strip().removesuffix('\\').strip() for v in settings.read_text().splitlines() if v.startswith("    ") and "=" in v]
if len(expected)!=11:
    raise ValueError(expected)
for item in expected:
    found=[x for x in props if x.startswith(item.split('=')[0]+'=')]
    if found!=[item]:
        raise ValueError((item,found))
if init.read_bytes()!=rc.read_bytes():
    raise ValueError('init script changed during build')
actions=[l.strip() for l in init.read_text().splitlines() if l and not l.startswith('#')]
if actions!=['on init','write /sys/fs/cgroup/apps/memory.high 5905580032','write /sys/fs/cgroup/apps/memory.swap.high 3221225472']:
    raise ValueError(actions)
verdicts=policy.read_text().splitlines()
if len(verdicts)!=8 or [row for row in verdicts if not row.endswith(' allow')]!=['init -> proc:file write deny']:
    raise ValueError(verdicts)
pages,size=next(l for l in live.read_text().splitlines() if l.startswith('PAGES ')).split()[1:]
print('Checked 11 settings, 2 cgroup writes, 8 access decisions')
print('Expected zram disk size on captured boot only (bytes):', int(pages)*50//100*int(size))
for path in (prop,init):
    print(sha256(path.read_bytes()).hexdigest(),path.name)
print('\n'.join(expected+actions))
