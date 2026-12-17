import os, stat, hashlib, sys
from pathlib import Path

def inventory(root):
    out = {}
    for p in (root, *root.rglob('*')):
        s = p.lstat()
        rel = str(p.relative_to(root)).replace('\\', '/')
        attrs = {k: os.getxattr(p, k, follow_symlinks=False) for k in os.listxattr(p, follow_symlinks=False)}
        if stat.S_ISREG(s.st_mode):
            data = hashlib.file_digest(p.open('rb'), 'sha256').hexdigest()
        elif stat.S_ISLNK(s.st_mode):
            data = '->' + os.readlink(p)
        else:
            data = None
        out[rel] = (s.st_mode, s.st_uid, s.st_gid, attrs, data)
    return out

mode, base_path, cand_path = sys.argv[1:4]
a = inventory(Path(base_path))
b = inventory(Path(cand_path))
print('base_entries', len(a), 'candidate_entries', len(b))
missing = sorted(set(a) - set(b))
extra = sorted(set(b) - set(a))
diffs = [k for k in sorted(set(a) & set(b)) if a[k] != b[k]]
print('missing', missing)
print('extra', extra)
print('changed', diffs[:20], 'changed_count', len(diffs))
assert not missing and not diffs
if mode == 'same':
    assert not extra, extra
else:
    dirs = {
        'etc/res',
        'etc/res/images',
        'etc/res/images/default',
        'etc/res/images/default/charger',
    }
    pngs = {
        'etc/res/images/default/charger/battery_fail.png':
            'a6adc7aaeee6bb1db8ad1dc3d6c2185b166fa106286092d300bfbb0aefae00a2',
        'etc/res/images/default/charger/battery_overheat.png':
            '32be74d87afd0215f08a48bbc1645d5ff6baa879726604b13123d115a6ab8328',
        'etc/res/images/default/charger/battery_scale.png':
            '7c95e165f9696d9aa61cf5abcb5cbbafd6a00e3ebb50ac20e1fbc533834a8cfe',
    }
    assert set(extra) == dirs | set(pngs), extra
    sel = {'security.selinux': b'u:object_r:vendor_configs_file:s0'}
    for d in dirs:
        st_mode, uid, gid, attrs, data = b[d]
        assert stat.S_ISDIR(st_mode), d
        assert (stat.S_IMODE(st_mode), uid, gid, attrs, data) == (0o755, 0, 2000, sel, None), (d, st_mode, uid, gid, attrs)
    for f, want_sha in pngs.items():
        st_mode, uid, gid, attrs, data = b[f]
        assert stat.S_ISREG(st_mode), f
        assert (stat.S_IMODE(st_mode), uid, gid, attrs, data) == (0o644, 0, 0, sel, want_sha), (f, st_mode, uid, gid, attrs, data)
print('VERIFY_OK', mode)
