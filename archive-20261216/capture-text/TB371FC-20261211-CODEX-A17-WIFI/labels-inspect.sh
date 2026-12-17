set -euo pipefail
t=$(mktemp -d /var/tmp/tb371fc-rc19h-inspect.XXXXXX)
trap 'if mountpoint -q "$t"; then umount "$t"; fi; rmdir "$t"' EXIT
mount -t erofs -o loop,ro /mnt/d/WSL/A17-RC11/vendor_a_RC19h.img "$t"
df -h /var/tmp /mnt/d
python3 - "$t" <<'PY'
import errno,os,sys,collections
root=sys.argv[1]
missing=collections.Counter()
for folder,dirs,files in os.walk(root,followlinks=False):
    for path in [folder] + [os.path.join(folder,f) for f in files] + [os.path.join(folder,f) for f in dirs if os.path.islink(os.path.join(folder,f))]:
        try:
            x=os.getxattr(path,'security.selinux',follow_symlinks=False)
            if not x or b'unlabeled' in x: raise OSError(errno.ENODATA,'unlabeled')
        except OSError as e:
            if e.errno!=errno.ENODATA: raise
            mode='link' if os.path.islink(path) else 'dir' if os.path.isdir(path) else 'file'
            missing[mode]+=1
            if sum(missing.values()) <= 30: print(mode,os.path.relpath(path,root))
print('missing:',dict(missing))
PY
mkfs.erofs -h | grep -E 'file-context|mount-point'
