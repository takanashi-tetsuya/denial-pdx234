"""Xperia 1 V local assembly and installation. Default mode asks before erasing."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT/'full')]
import images
import install
from stock import collect, require

TAG = 'v2026.12.19-local1'
BUNDLE = 'pdx234-local-v1.zip'
BASE = 'denial-mobile-2026.12.06.zip'
PUBLIC = {
    BUNDLE: ('https://github.com/takanashi-tetsuya/denial-pdx234/releases/download/' + TAG + '/',
             '888d5a949493efb0a385399783f120bf1bb0b492fe4159c3223377710de92518', 453001610),
    BASE: ('https://packages.denialwm.org/images/',
           '1df32991690296a087b768eefa43de86d39f7f921c34ef14196f2928a92c6666', 2383250847),
}


def fetch(name, cache, offline):
    url, digest, length = PUBLIC[name]
    path = cache / name
    if not path.exists():
        require(not offline, 'Missing cached file: ' + str(path))
        print('Downloading', name, flush=True)
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as f:
            tmp = Path(f.name)
        try:
            subprocess.run(['curl', '-q', '--fail', '--location', '--proto', '=https',
                            '--proto-redir', '=https', '--retry', '3', '--connect-timeout', '30',
                            '--max-filesize', str(length), '--output', tmp, url + name], check=True)
            require(tmp.stat().st_size == length and install.digest(tmp) == digest, 'Bad download: ' + name)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    else:
        require(path.stat().st_size == length and install.digest(path) == digest, 'Bad cached file: ' + str(path))
    return path


def prepare(work, cache, args, device):
    files, scratch, kit = work / 'files', work / 'extract', work / 'kit'
    scratch.mkdir()
    collect(files, scratch, args.stock, device)
    shutil.rmtree(scratch)
    (kit / 'packages').mkdir(parents=True)
    print('Assembling boot images on this computer.', flush=True)
    with zipfile.ZipFile(fetch(BUNDLE, cache, args.offline)) as bundle:
        images.build(bundle, files, work, kit)
        for name in install.FILES:
            with bundle.open(name) as src, (kit/name).open('xb') as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
    for name in ('PAYLOAD.sha256', 'versions.tsv'):
        shutil.copyfile(ROOT/'full'/name, kit/name)
    with zipfile.ZipFile(fetch(BASE, cache, args.offline)) as z:
        print('Extracting official Denial userdata and checking all 48 files.', flush=True)
        with z.open(BASE[:-4]+'/userdata.img') as src, (kit/'userdata.img').open('xb') as dst:
            shutil.copyfileobj(src, dst, 4 << 20)
    install.BASE = kit
    install.verify()


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='Check Android and build everything without rebooting')
    mode.add_argument('--verify-only', action='store_true', help='Build and check from local Sony SIN files without USB')
    p.add_argument('--stock', type=Path, help='Directory containing the three unmodified Sony .sin files')
    p.add_argument('--cache', type=Path, default=Path(os.environ.get('XDG_CACHE_HOME') or Path.home()/'.cache')/'pdx234')
    p.add_argument('--offline', action='store_true', help='Use cached downloads only')
    p.add_argument('--adb', default='adb')
    p.add_argument('--fastboot', default='fastboot')
    args = p.parse_args()
    require(sys.platform.startswith('linux') and sys.version_info >= (3, 10), 'Linux and Python >= 3.10 required')
    require(shutil.which('mkfs.erofs'), 'Install erofs-utils (tested with 1.9.4).')
    if args.stock is None:
        args.stock = ROOT/'stock'
        if not args.stock.exists() and (ROOT/'XQ-DQ72_Customized_TW_67.2.A.3.178').is_dir():
            args.stock = ROOT/'XQ-DQ72_Customized_TW_67.2.A.3.178'
    device = None
    if not args.verify_only:
        require(shutil.which(args.adb) and shutil.which(args.fastboot), 'Need adb and fastboot on PATH.')
        if not args.check:
            require(sys.stdin.isatty(), 'Use an interactive terminal. No unattended erasure.')
            print('CLEAN INSTALL: erases shared userdata on both slots and replaces boot_b.')
            print('Only for an unlocked 512 GB XQ-DQ72 TW 67.2.A.3.178 on A. Stock B chain untested.')
            print('Back up first. Installation requires a typed confirmation after verification.')
        device = install.Installer(args.adb, args.fastboot)
        device.android()
    cache = args.cache.expanduser().resolve()
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    required = (6 << 30) + sum(v[2] for n,v in PUBLIC.items() if not (cache/n).exists())
    require(shutil.disk_usage(cache).free >= required, 'Insufficient disk space. Allow 10 GiB free.')
    with tempfile.TemporaryDirectory(prefix='private-', dir=cache) as tmp:
        prepare(Path(tmp), cache, args, device)
        if args.verify_only or args.check:
            print('PASS. No reboot or partition write.')
            return
        device.install()


if __name__ == '__main__':
    try:
        main()
    except (OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        raise SystemExit(f'Stopped: {exc}. Check local/README.md before retrying.')
