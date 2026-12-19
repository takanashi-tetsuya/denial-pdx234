"""Offline maintainer check of the new release against the local stock input set."""
from pathlib import Path
import json
import subprocess
import sys
import zipfile
from images import GPU, BRIDGE, preset, ROOT, MODES
from stock import sha, inputs, require
sys.path.insert(0, str(ROOT/'full'))
import install


def audit(bundle, kit, files):
    install.BASE = kit
    install.verify()
    excluded = set(inputs().values())
    samples = set()
    for path, expected in inputs().items():
        data = (files/path[1:]).read_bytes()
        require(sha(data) == expected, 'Incorrect stock reference')
        samples.add(data)
    with zipfile.ZipFile(bundle) as z:
        allow = set(install.FILES) | {'boot.json', 'provision.json', 'kernel', 'rescue-marker'}
        allow.update(mode+'.footer' for mode in MODES)
        for mode in ('boot', 'provision'):
            manifest = json.loads(z.read(mode+'.json'))
            omitted = {p for p, (_, kind, _) in manifest.items() if kind == 'local'}
            require(len(omitted) == 46, 'Stock omission count')
            for p, (_, kind, key) in manifest.items():
                if kind == 'file':
                    allow.add('objects/'+key)
                    require(key not in excluded, 'Stock object: ' + p)
            bridge = z.read('objects/'+manifest[BRIDGE][2])
            for offset, data in preset():
                require(bridge[offset:offset+len(data)] == data, 'Preset present')
        require(set(z.namelist()) == allow and len(z.namelist()) == len(allow), 'Extra ZIP entry')
        kernel = z.read('kernel')
        for offset, size, _ in GPU:
            require(not any(kernel[offset:offset+size]), 'GPU firmware present')
        for item in z.namelist():
            data = z.read(item)
            if item in install.FILES:
                require(sha(data) == install.digest(kit/item), 'Package mismatch')
                data = subprocess.check_output(['zstd','-dc'],input=data)
            if item.startswith('objects/'):
                require(sha(data) == item[8:], 'Object mismatch')
            for original in samples:
                require(original not in data, 'Stock input found in ' + item)
    print('Checked archive membership, 43 decompressed packages, 45 stock files, GPU and preset slots.')


if __name__ == '__main__':
    audit(*map(Path,sys.argv[1:]))
