"""Build the two temporary boot images from the verified private RC1 and its checked tail."""
import shutil, struct, sys, tempfile
from pathlib import Path
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/'tools'))
from repack import avb, check, digest, RELEASE, SIZE, run

kit, checked = map(Path, sys.argv[1:3])
frozen = Path(sys.argv[3]) if len(sys.argv)==4 else None
source = kit/'boot.img'
raw = source.read_bytes()
check(len(raw)==SIZE and digest(raw)=='543d078a7019bf691164026b2c8f6bf5e04fd56192dc19cc0e1638b3553e40ab','RC1 mismatch')
n = struct.unpack_from('<I',raw,8)[0]
cut = 4096 + n + (-n)%4096
prefix = raw[:cut]
tail = (checked/'tail.erofs').read_bytes()
check(raw[cut:].startswith(tail), 'RC1 tail mismatch')
props,salt = avb(source)
cpio = (checked/'inputs/sdp.cpio').read_bytes()
check(digest(cpio)=='174dac57d1a6502e9b7f0071903b6674a8aaede0b357a17b780d8c0ef38b51ca' and prefix.count(cpio)==1,'unexpected init')
i = cpio.rindex(b'TRAILER!!!')-110
name = b'etc/stay-in-rescue\0'
record = b'070701'+b''.join(b'%08X'%v for v in [0x650041,0o100644,0,0,1,0,0,0,0,0,0,len(name),0])+name
record += bytes(-len(record)%4)
check(cpio[i:i+6]==b'070701' and not any(cpio[-len(record):]), 'cpio padding')
new = cpio[:i]+record+cpio[i:-len(record)]
def listing(data):
    return run('cpio','-it','--quiet',input=data)
check(listing(new)==listing(cpio)+name[:-1]+b'\n','rescue marker')
def emit(work, data, output):
    path = work/'boot.img'
    path.write_bytes(data)
    run('avbtool','add_hash_footer','--image',path,'--partition_size',str(SIZE),
        '--partition_name','boot','--algorithm','NONE','--hash_algorithm','sha256','--salt',salt,
        '--rollback_index','1780272000',*[s for k,v in props for s in ('--prop',k+':'+v)])
    run('avbtool','verify_image','--image',path)
    check(path.stat().st_size==SIZE and avb(path)==(props,salt) and path.read_bytes().startswith(data),'invalid image')
    path.replace(kit/output)
    print(output,digest((kit/output).read_bytes()))
with tempfile.TemporaryDirectory(dir=kit.parent) as tmp:
    work = Path(tmp)
    emit(work,prefix.replace(cpio,new)+tail,'installer.img')
    root = work/'root'
    run('fsck.erofs','--extract='+str(root),checked/'tail.erofs')
    base = root/RELEASE
    for name in ('provision','install-ucm','versions.tsv','packages.sha256'):
        f = base/'libexec'/name
        check(not f.exists(),'unexpected input')
        shutil.copyfile(here/name,f)
        f.chmod(0o644 if '.' in name else 0o755)
    system = base/'systemd/system'
    drop = system/'phonewave-flashed-packages.service.d'
    drop.mkdir()
    (drop/'50-pdx234.conf').write_text('[Service]\nExecStart=\nExecStart=/usr/lib/modules/%v/libexec/provision\nTimeoutStartSec=900s\n')
    (system/'denial.service.d/90-provision.conf').write_text('[Unit]\nRequires=phonewave-flashed-packages.service\nAfter=phonewave-flashed-packages.service\n')
    target = work/'tail.erofs'
    if frozen:
        # Validate the archived filesystem against every generated file, even on
        # runners with a different EROFS compressor.
        shutil.copyfile(frozen, target)
    else:
        run('mkfs.erofs','--quiet','-b4096','-zlz4hc','--all-root','-U3946cd96-0fdd-4c9a-8503-8dbf55a81217','-T0',target,root)
    run('fsck.erofs','--extract='+str(work/'check'),target)
    run('diff','--no-dereference','-qr',root,work/'check')
    emit(work,prefix+target.read_bytes(),'provision.img')
