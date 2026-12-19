"""Maintainer-only. Export sanitized components from an offline, verified RC2 kit."""
import json
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile
import zipfile

from images import BRIDGE, CUT, GPU, MODES, REL, ROOT, preset, replace
from stock import require, sha
sys.path.insert(0, str(ROOT/'full'))
import install


def put(z, name, data, compress=True):
    item = zipfile.ZipInfo(name)
    item.compress_type = zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED
    z.writestr(item, data)


def export(kit, out):
    install.BASE = kit
    install.verify()
    objects = set()
    with zipfile.ZipFile(out, 'x') as z, tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in install.FILES:
            put(z, name, (kit/name).read_bytes(), False)
        for mode in MODES:
            raw = (kit/(mode+'.img')).read_bytes()
            end = CUT + 4096*struct.unpack_from('<I', raw, CUT+1060)[0]
            require(raw[end:end+4] == b'AVB0', 'Missing RC2 footer')
            put(z, mode+'.footer', raw[end:])
            if mode == 'boot':
                prefix = raw[:CUT]
                put(z, 'kernel', replace(prefix, [(off, bytes(size)) for off, size, _ in GPU]))
            elif mode == 'installer':
                marker = raw[50305720:50305964]
                require(replace(prefix, [(50305720, marker)]) == raw[:CUT], 'Unexpected rescue image')
                put(z, 'rescue-marker', marker)
                continue
            else:
                require(prefix == raw[:CUT], 'Unexpected provisioning image')
            tail = work/'tail.erofs'
            tail.write_bytes(raw[CUT:end])
            subprocess.run(['fsck.erofs', '--extract='+str(work/mode), tail], check=True)
            tree = work/mode/REL
            manifest = {}
            for p in sorted(tree.rglob('*')):
                name = str(p.relative_to(tree))
                access = stat.S_IMODE(p.lstat().st_mode)
                kind, arg = 'local', ''
                if p.is_symlink():
                    kind, arg = 'link', str(p.readlink())
                elif p.is_dir():
                    kind = 'dir'
                elif name.startswith('firmware/') and name != 'firmware/qcom/sm8550/Xperia-PDX234-tplg.bin':
                    pass
                elif name.startswith('pdx234-dap/') and p.name not in ('pcm.so', 'dolby', 'bridge'):
                    pass
                else:
                    data = p.read_bytes()
                    if name == BRIDGE:
                        data = replace(data, preset())
                    kind, arg = 'file', sha(data)
                    if arg not in objects:
                        put(z, 'objects/'+arg, data)
                        objects.add(arg)
                manifest[name] = (access, kind, arg)
            put(z, mode+'.json', json.dumps(manifest).encode())
            print(mode, 'omitted', sum(v[1]=='local' for v in manifest.values()), 'stock files')
    print(install.digest(out), out.name)


if __name__ == '__main__':
    export(*map(Path, sys.argv[1:]))
