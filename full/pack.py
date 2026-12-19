"""Recreate the tested RC2 ZIP from an extracted kit or a rebuilt payload."""
import argparse
from pathlib import Path
import shutil
import time
import zipfile
import install

HERE = Path(__file__).resolve().parent
# ZIP records include the original file timestamps. Freeze them to the tested archive.
times = {'boot.img':'172048', 'installer.img':'172416', 'provision.img':'172416',
         'userdata.img':'172054', 'versions.tsv':'172426', 'PAYLOAD.sha256':'172430',
         'install.py':'172740', 'INSTALL.md':'172628'}
for i, filename in enumerate(install.FILES):
    times[filename] = '172058' if i<30 else '172100'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('kit', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    install.BASE = a.kit.resolve()
    install.verify()
    order = list(times)[:5] + install.FILES + ['PAYLOAD.sha256','install.py','INSTALL.md']
    with zipfile.ZipFile(a.output,'x',allowZip64=True) as out:
        for name in order:
            src = {'INSTALL.md': HERE/'archive', 'install.py': HERE}.get(name,install.BASE)/name
            stamp = time.strptime('20261219'+times[name],'%Y%m%d%H%M%S')
            info = zipfile.ZipInfo(name,stamp[:6])
            info.external_attr = 0o100664 << 16
            info.file_size = src.stat().st_size
            if name.endswith('.img') or name=='versions.tsv':
                info.compress_type = zipfile.ZIP_DEFLATED
                info._compresslevel = 2
            with src.open('rb') as f, out.open(info,'w') as dst:
                shutil.copyfileobj(f,dst,1024*1024)
    print(install.digest(a.output), a.output.name)


if __name__=='__main__':
    main()
