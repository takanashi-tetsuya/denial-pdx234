"""Read only the matching Sony Android build, via unprivileged ADB or local SIN."""
import ctypes
import hashlib
from pathlib import Path
import shutil
import sys
import struct
import subprocess
import tarfile
import zipfile

HERE = Path(__file__).resolve().parent
SINS = {
    'bluetooth': 'f6984d74375c345dbbcd9e2d03dc54d7ad951ecc896086d42583a69520584a14',
    'modem': 'be9782d9b5c7c170f6b9d8253733b7b87ed18d33821897f0a2a07bbe35babc02',
    'super': 'bbb7f1c7dde28db609cee504830138420e1a1b89cee9c12f0b3cdda30180b4f9',
}
# Linear extents from the SHA-256 pinned TW super metadata, in 512-byte sectors.
RANGES = {'system': (6825984, 2017472), 'vendor': (10866688, 3686536)}


def require(ok, msg):
    if not ok:
        raise SystemExit(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unpack_sin(folder, name, work):
    """Only materialize the requested partitions. Never extract TAR paths."""
    path = folder / (name + '_X-FLASH-ALL-25B1.sin')
    require(path.is_file(), f'Need {path.name} in {folder}. See local/README.md.')
    print('Checking Sony', path.name, flush=True)
    with path.open('rb') as src:
        h = hashlib.sha256()
        for block in iter(lambda: src.read(4 << 20), b''):
            h.update(block)
        require(h.hexdigest() == SINS[name], 'Wrong or damaged Sony file: ' + path.name)
        src.seek(0)
        with tarfile.open(fileobj=src, mode='r:') as archive:
            if name == 'bluetooth':
                (work / name).write_bytes(archive.extractfile('bluetooth.000').read())
                return
            ranges = RANGES if name == 'super' else {name: (0, 0x11c4f * 8)}
            for part, (_, count) in ranges.items():
                with (work / part).open('xb') as f:
                    f.truncate(count * 512)
            decode = ctypes.CDLL('liblz4.so.1').LZ4_decompress_safe
            decode.argtypes = (ctypes.c_char_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int)
            decode.restype = ctypes.c_int
            for entry in archive:
                if entry.name.endswith('.cms'):
                    continue
                with archive.extractfile(entry) as f:
                    magic, major, _, head, ch, bs, total, chunks, _ = struct.unpack('<I4H4I', f.read(28))
                    require((magic, major, head, ch, bs) == (0xed26ff3a, 1, 28, 12, 4096), 'Unknown SIN')
                    pos = 0
                    for _ in range(chunks):
                        kind, _, blocks, size = struct.unpack('<HHII', f.read(12))
                        data = f.read(size - 12)
                        start, pos = pos, pos + blocks * bs
                        if kind == 0xcac3:
                            continue
                        for part, (sector, count) in ranges.items():
                            base = sector * 512
                            lo, hi = max(start, base), min(pos, base + count * 512)
                            if lo >= hi:
                                continue
                            if kind == 0xcac2:
                                chunk = data * ((hi - lo) // 4)
                            elif kind == 0xcac1:
                                chunk = data[lo-start:hi-start]
                            else:
                                require(kind == 0xcac5 and blocks * bs <= 512 << 20, 'Unknown Sony chunk')
                                buf = ctypes.create_string_buffer(blocks * bs)
                                require(decode(data, buf, len(data), len(buf)) == len(buf), 'Invalid LZ4 data')
                                chunk = buf[lo-start:hi-start]
                            require(len(chunk) == hi - lo, 'Short SIN')
                            with (work / part).open('r+b') as out:
                                out.seek(lo - base)
                                out.write(chunk)
                    require(pos == total * bs, 'Incomplete SIN')


# The five files are contiguous in the pinned FAT images. Check each digest too.
FAT = {
    'hmtbtfw20.tlv': ('bluetooth', 176128, 230844),
    'hmtnv20.b31': ('bluetooth', 1060864, 9042),
    'amss20.bin': ('modem', 56913920, 6135872),
    'phy_ucode20.elf': ('modem', 68988928, 299628),
    'qdss_trace_config_v2.cfg': ('modem', 69316608, 4911),
}


def inputs():
    files = {}
    for line in (HERE / 'vendor.sha256').read_text().splitlines():
        digest, path = line.split()
        files['/vendor/' + path] = digest
    files.update({
        '/vendor/firmware/egisap.mbn': '9aef680c7d7032c3a205585825eb94f02b071729e2c7fa9bb15ee69c17228495',
        '/vendor/firmware/a740_zap.mbn': '2e053c392b65de3ff2491f4f7e2820374c2df603679a423248074635ec8c6dec',
        '/vendor/lib64/libcammw.so': '768f19d85801984f151cf75d5d083a8615653112c7e5e785e8edca8cdfee71fd',
    })
    for line in (HERE / 'runtime.sha256').read_text().splitlines():
        digest, name = line.split()
        prefix = '/system/lib64/'
        if name in ('libc.so', 'libdl.so', 'libdl_android.so', 'libm.so'):
            prefix = '/apex/com.android.runtime/lib64/bionic/'
        elif name == 'linker64':
            prefix = '/apex/com.android.runtime/bin/'
        elif name == 'libswdap.so':
            prefix = '/vendor/lib64/soundfx/'
        elif name == 'dax-default.xml':
            prefix = '/vendor/etc/dolby/'
        elif name in ('libdapparamstorage.so', 'libdlbpreg.so', 'vendor.dolby.hardware.dms@2.0.so'):
            prefix = '/vendor/lib64/'
        files[prefix + name] = digest
    return files


def ext(image, path):
    debugfs = shutil.which('debugfs') or '/usr/sbin/debugfs'
    return subprocess.check_output([debugfs, '-R', 'cat ' + path, image],
                                   stderr=subprocess.DEVNULL, timeout=45)


def from_sin(folder, work, path):
    if Path(path).name in FAT:
        part, offset, length = FAT[Path(path).name]
        if not (work / part).exists():
            unpack_sin(folder, part, work)
        with (work / part).open('rb') as f:
            f.seek(offset)
            return f.read(length)
    if not (work / 'vendor').exists():
        unpack_sin(folder, 'super', work)
    if path.startswith('/apex/'):
        runtime = work / 'runtime'
        if not runtime.exists():
            apex = work / 'runtime.apex'
            apex.write_bytes(ext(work / 'system', '/system/apex/com.android.runtime.apex'))
            with zipfile.ZipFile(apex) as z:
                runtime.write_bytes(z.read('apex_payload.img'))
        return ext(runtime, path.removeprefix('/apex/com.android.runtime'))
    if path.startswith('/system/'):
        return ext(work / 'system', path)
    return ext(work / 'vendor', path.removeprefix('/vendor'))


def collect(dest, scratch, folder, phone=None):
    expected = inputs()
    missing = {}
    for path, digest in expected.items():
        out = dest / path[1:]
        out.parent.mkdir(parents=True, exist_ok=True)
        if phone:
            # Binary output only. Permission messages and short reads never pass.
            result = subprocess.run([phone.adb, '-s', phone.serial, 'exec-out', 'cat', path],
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    stdin=subprocess.DEVNULL, timeout=30)
            if result.returncode == 0 and sha(result.stdout) == digest:
                out.write_bytes(result.stdout)
                continue
        missing[path] = digest
    print(f'ADB supplied {len(expected)-len(missing)}/{len(expected)} verified inputs.', flush=True)
    if missing:
        parts = sorted({FAT.get(Path(p).name, ('super',))[0] for p in missing})
        print('Local Sony files needed:', ', '.join(p + '_X-FLASH-ALL-25B1.sin' for p in parts))
        if phone and sys.stdin.isatty() and any(
                not (folder / (part + '_X-FLASH-ALL-25B1.sin')).is_file() for part in parts):
            print('Android did not supply all required files. No write has started.')
            answer = input('Path to the matching Sony SIN folder (Enter to cancel): ').strip()
            require(answer, 'Cancelled before any reboot.')
            folder = Path(answer).expanduser()
        for part in parts:
            require((folder / (part + '_X-FLASH-ALL-25B1.sin')).is_file(),
                    f'Place the matching files in {folder} or use --stock DIR. No flash attempted.')
        for path, digest in missing.items():
            data = from_sin(folder, scratch, path)
            require(sha(data) == digest, 'Sony input mismatch: ' + path)
            (dest / path[1:]).write_bytes(data)
    print(f'All {len(expected)} stock files verified locally.', flush=True)
