"""Reconstruct only the three byte-locked RC2 images. No signing or private keys."""
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET

import firmware
from stock import HERE, inputs, require, sha

ROOT = HERE.parent
REL = '7.3.7-pdx234-p0'
CUT = 57131008
GPU = [(4096 + 26707680, 76724, 'a740_sqe.fw'),
       (4096 + 26784416, 66844, 'gmu_gen70200.bin'),
       (4096 + 26851264, 12088, 'a740_zap.mbn')]
BRIDGE = 'pdx234-dap/bridge'
UUIDS = {'boot': '18358cca-b5b7-4a42-9a7c-ad2ac587efaf',
         'provision': '3946cd96-0fdd-4c9a-8503-8dbf55a81217'}
MODES = ('boot', 'installer', 'provision')
PROFILE = ('reverb-suppression-amount', 'reverb-suppression-enable', 'ieq-amount',
           'ieq-enable', 'surround-boost', 'surround-decoder-enable',
           'volume-leveler-in-target', 'volume-leveler-out-target', 'volume-leveler-amount')


def preset(xml=None):
    """Offsets in our fixed bridge build, only the Music constants from preset.py."""
    if xml is None:
        return [(0x1060, bytes(160))] + [(0xf34 + 12*i, bytes(4)) for i in range(len(PROFILE))]
    root = ET.parse(xml)
    music = root.find(".//profile[@name='Music']/data")
    sp = music.find("endpoint_type[@id='speaker']")
    name = sp.find("include").get("ieq_preset")
    bands = root.findall(f".//preset[@id='{name}'][@type='ieq']/data/ieq-bands/band_ieq")
    arrays = [int(b.get(key)) for key in ('target', 'frequency') for b in bands]
    fields = [(0x1060, struct.pack('<40i', *arrays))]
    for i, tag in enumerate(PROFILE):
        elem = sp.find(tag) if sp.find(tag) is not None else music.find(tag)
        v = elem.get('value')
        v = int(v == 'true') if v in ('true', 'false') else int(v)
        # AArch64 MOVZ / MOVN w1, #imm16 in our own MIT-licensed adapter.
        word = (0x52800001 | v << 5) if v >= 0 else (0x12800001 | (~v) << 5)
        fields.append((0xf34 + 12*i, struct.pack('<I', word)))
    return fields


def replace(raw, fields, empty=False):
    result = bytearray(raw)
    for offset, data in fields:
        if empty:
            require(not any(result[offset:offset+len(data)]), 'Expected empty template slot')
        result[offset:offset+len(data)] = data
    return bytes(result)


def restore(tree, files):
    vendor = files / 'vendor'
    fw = tree / 'firmware'
    firmware.stage(vendor, fw)
    subprocess.run([sys.executable, '-IB', HERE/'camera.py', vendor/'lib64/libcammw.so', fw],
                   stdout=subprocess.DEVNULL, check=True)
    shutil.copyfile(vendor/'firmware/egisap.mbn', fw/'sony/pdx234/egisap.mbn')
    for line in (HERE/'runtime.sha256').read_text().splitlines():
        _, name = line.split()
        if name != 'dax-default.xml':
            src, = [files/path[1:] for path in inputs() if Path(path).name == name]
            shutil.copyfile(src, tree/'pdx234-dap'/name)
    bridge = tree / BRIDGE
    bridge.write_bytes(replace(bridge.read_bytes(), preset(vendor/'etc/dolby/dax-default.xml'), True))


def build(bundle, files, work, kit):
    expected = {p: h for h, p in (line.split() for line in (ROOT/'full/PAYLOAD.sha256').read_text().splitlines())}
    fields = []
    for off, size, name in GPU:
        data = (files/'vendor/firmware'/name).read_bytes()
        require(len(data) == size, 'GPU file size mismatch')
        fields.append((off, data))
    prefix = replace(bundle.read('kernel'), fields, True)
    for mode in MODES:
        if mode != 'installer':
            root = work / mode
            tree = root / REL
            tree.mkdir(parents=True)
            root.chmod(0o755)
            tree.chmod(0o755)
            manifest = json.loads(bundle.read(mode + '.json'))
            links = []
            for path, (access, kind, arg) in manifest.items():
                dest = tree/path
                require(tree in dest.resolve().parents, 'Bad template path')
                if kind == 'dir':
                    dest.mkdir()
                elif kind == 'link':
                    require(tree in (dest.parent/arg).resolve().parents, 'Bad symlink')
                    links.append((dest, arg))
                elif kind == 'file':
                    dest.write_bytes(bundle.read('objects/' + arg))
                else:
                    require(kind == 'local', 'Bad template entry')
            restore(tree, files)
            require({str(p.relative_to(tree)) for p in tree.rglob('*')} ==
                    {k for k, v in manifest.items() if v[1] != 'link'}, 'Incomplete image tree')
            for path, (access, kind, _) in manifest.items():
                if kind != 'link':
                    (tree/path).chmod(access)
            for dest, target in links:
                dest.symlink_to(target)
            tail = work / (mode + '.erofs')
            subprocess.run(['mkfs.erofs', '--quiet', '-b4096', '-zlz4hc', '--all-root',
                            '-U' + UUIDS[mode], '-T0', tail, root], check=True)
        head = prefix
        if mode == 'installer':
            head = replace(prefix, [(50305720, bundle.read('rescue-marker'))])
        raw = head + tail.read_bytes() + bundle.read(mode + '.footer')
        name = mode + '.img'
        require(sha(raw) == expected[name], name + ' differs from RC2. Check erofs-utils 1.9.4 and liblz4 1.10.0.')
        (kit/name).write_bytes(raw)
        print('Verified', name, sha(raw), flush=True)
