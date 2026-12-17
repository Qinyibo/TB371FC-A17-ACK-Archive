# SPDX-License-Identifier: Apache-2.0
"""Compile the TB371FC early filesystem from an explicit board manifest."""
from pathlib import Path
from hashlib import sha256
import argparse
import gzip
import shlex
import subprocess

BOARD = Path(__file__).resolve().parent


def check_file(p, digest):
    if not p.is_file() or p.is_symlink() or sha256(p.read_bytes()).hexdigest() != digest:
        raise ValueError(('missing or modified board input', p))


def assemble(opts):
    check_file(opts.init, 'ddba36e4fc7840a71bbab7ff05f0564cee118e4ae15b9a2974c638b1f96acdb3')
    check_file(BOARD/'fstab.tb371fc', '219d304d16d3a032ef1ed6dc02391b9ce3cbef6f1dfa28cee93411f75ea1cfb3')
    check_file(opts.dtb, opts.dtb_sha256)
    modules = opts.modules
    expected = (opts.manifest/'boot.load').read_text().splitlines()
    if (modules/'modules.load').read_text().splitlines() != expected:
        raise ValueError('module load order')
    module_names = expected + ['modules.load', 'modules.softdep', 'modules.dep', 'modules.alias']
    if len(module_names) != len(set(module_names)) or set(module_names) != {p.name for p in modules.iterdir()}:
        raise ValueError('first stage module inventory')
    files = {'init': opts.init, 'fstab.tb371fc': BOARD/'fstab.tb371fc',
             'system/etc/ramdisk/build.prop': BOARD/'build.prop'}
    files.update({'lib/modules/'+name: modules/name for name in module_names})
    for line in (BOARD/'firmware.sha256').read_text().splitlines():
        digest, name = line.split()
        if name in files or not name.startswith('lib/firmware/') or '..' in Path(name).parts:
            raise ValueError(('firmware path', name))
        check_file(opts.firmware/name, digest)
        files[name] = opts.firmware/name
    table = (BOARD/'initramfs.list').read_text().splitlines()
    parents = {p for name in files if name.startswith('lib/') for p in Path(name).parents if p != Path('.')}
    table += [f'dir /{d} 0755 0 0' for d in sorted(parents)]
    for name, path in sorted(files.items()):
        if not path.is_file() or path.is_symlink() or len(str(path).split()) != 1:
            raise ValueError(('invalid first stage path', path))
        mode = '0755' if name == 'init' else '0644'
        table.append(f'file /{name} {path} {mode} 0 0')
    opts.output.mkdir()
    listing = opts.output/'entries.list'
    listing.write_text('\n'.join(table)+'\n')
    raw = subprocess.check_output([opts.kout/'usr/gen_init_cpio', '-t', '1230768000', listing])
    rd = opts.output/'ramdisk'
    with rd.open('xb') as f:
        subprocess.run(['gzip', '-9', '-n'], input=raw, stdout=f, check=True)
    kernel = opts.kout/'arch/arm64/boot/Image.gz'
    image = opts.output/'boot.img'
    args = shlex.split((BOARD/'header.args').read_text())
    subprocess.run(['mkbootimg', *args, '--kernel', kernel, '--dtb', opts.dtb,
                    '--ramdisk', rd, '--output', image], check=True)
    if image.stat().st_size > 96*1024*1024:
        raise ValueError(('boot_a capacity', image.stat().st_size))
    out = opts.output/'unpacked'
    actual = shlex.split(subprocess.check_output(['unpack_bootimg', '--boot_img', image,
                         '--out', out, '--format=mkbootimg'], text=True))
    for key, src in [('kernel',kernel),('dtb',opts.dtb),('ramdisk',rd)]:
        i = actual.index('--'+key)
        if actual[i+1] != str(out/key) or (out/key).read_bytes() != src.read_bytes():
            raise ValueError(('boot payload', key))
        del actual[i:i+2]
    if actual != args or gzip.decompress((out/'ramdisk').read_bytes()) != raw:
        raise ValueError('boot header or archive mismatch')
    print(image, image.stat().st_size, sha256(image.read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ('init','kout','modules','manifest','firmware','dtb','output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--dtb-sha256',required=True)
    assemble(parser.parse_args())

