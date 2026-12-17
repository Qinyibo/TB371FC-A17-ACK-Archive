"""Exercise the delivery checker on disposable host copies of the two board RC inputs."""
import os,runpy,tempfile
from pathlib import Path
t=Path(os.environ["t44"])
test=runpy.run_path(str(Path(os.environ["up"])/'check-vendor.py'))['check_loads']
board=Path(os.environ['p'])
gate=Path(os.environ['job'])/'release/gate/modules.tsv'
src=board/'rootdir/init.tb371fc.rc'
audio=board/'audio/init.tb371fc.audio.rc'
common='on init\n    insmod /vendor/lib/modules/camcc-sm8250.ko'
cases=[
    ('initial','hw',None,None,None),
    ('camera invisible','hw',common,common.replace('on init','on property:unfired=1'),'unexpected module trigger'),
    ('FUSE late','hw','on early-init','on boot','unexpected module trigger'),
    ('conditional boot','hw','on boot','on boot && property:unfired=1','unexpected module trigger'),
    ('audio too early','audio','on post-fs','on early-init','unexpected module trigger'),
    ('service context','audio','on post-fs','service test /vendor/bin/false','unexpected module trigger'),
    ('stale image','hw','enable=0','enable=1','differs from board source'),
    ('extra RC','extra',None,None,'unexpected module trigger'),
    ('missing path','hw','insmod /vendor/lib/modules/fuse.ko','insmod','missing module path'),
    ('wrong directory','hw','/vendor/lib/modules/fuse.ko','/tmp/fuse.ko','invalid module path'),
    ('missing driver','hw','    insmod /vendor/lib/modules/tb371fc_ctn730.ko','','vendor rc coverage'),
]
for name,which,old,new,error in cases:
    with tempfile.TemporaryDirectory(dir=t) as root:
        d=Path(root)
        (d/'rootdir').mkdir()
        (d/'audio').mkdir()
        (d/'vendor/etc/init/hw').mkdir(parents=True)
        for part,filepath,output in [('hw',src,'hw/init.tb371fc.rc'),('audio',audio,'init.tb371fc.audio.rc')]:
            source=d/filepath.relative_to(board)
            data=filepath.read_text()
            if old and which==part:
                assert data.count(old)==1
                data=data.replace(old,new)
            source.write_text(filepath.read_text() if name=='stale image' else data)
            (d/'vendor/etc/init'/output).write_text(data)
        if which=='extra':
            (d/'vendor/etc/init/hw/not-imported.rc').write_text('on init\n    insmod /vendor/lib/modules/hi1339_raw.ko\n')
        test.__globals__['BOARD']=d
        try:test(d/'vendor',gate)
        except ValueError as exc:
            if not error or error not in str(exc):raise
            print('REJECT',name,error)
        else:
            if error:raise ValueError('false green: '+name)
            print('MATCH',name)
