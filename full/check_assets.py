"""Only publish a draft whose remote digests match the entire local file set."""
import hashlib
from pathlib import Path
import sys

files = {'pdx234-20261219-rc2-full.zip.part00','pdx234-20261219-rc2-full.zip.part01',
         'INSTALL.md','PAYLOAD.sha256','versions.tsv','PARTS.sha256','SHA256SUMS'}
remote = dict(line.split('\t') for line in Path(sys.argv[1]).read_text().splitlines())
if remote.keys()!=files or {p.name for p in Path.cwd().iterdir()}!=files:
    raise SystemExit('Unexpected release assets')
for name in sorted(files):
    with open(name,'rb') as fd:
        if remote[name]!='sha256:'+hashlib.file_digest(fd,'sha256').hexdigest():
            raise SystemExit('Remote hash mismatch for '+name)
    print('Verified',name)
