#!/usr/bin/env python3
"""Offline, one specific development boot image to private RC1. Does not use USB."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess as sp
import tempfile

BASE = "391422d7529475b42290da04eed412e7ce88a97bd6b8e7a7785b42bc196d7129"
KERNEL = "3ca7d354b609ab61e924602fcd7eda4322442ac9e960fbd54c0865c015cff9cd"
RAMDISK = "dd5ac5d497d6df638e234caee1a611a0610a3788bed3001981d79e50ce5a385c"
RELEASE = "7.3.7-pdx234-p0"
SIZE = 100663296
KEEP = set("""
71-pdx234-torch.rules board.py cci-late egis-fprintd egis-fs egis-qtee-worker
egis-storage egis-storage.sha256 egis-wall enable-sleep install-limit nfc-owner
nfc-presence.py nfc-register open-camera pdx234-gatekeeper-worker pdx234-gk-check
pdx234-speaker-limit.service pdx234_nci.ko restore-charge-limit select-output
shutter speaker-cal.py speaker-limit stock-firmware braun braunctl helper
libfprint-2.so.2 pr-links pr-heads pr.sha256
""".split())


def check(cond, error):
    if not cond:
        raise SystemExit(error)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(*args, **kw):
    return sp.check_output(args, **kw)


def avb(path):
    info = run("avbtool", "info_image", "--image", path).decode()
    check(re.search(r"^Algorithm:\s+NONE$", info, re.M), "Expected unsigned boot")
    check(re.search(r"^Rollback Index:\s+1780272000$", info, re.M), "Rollback mismatch")
    return (re.findall(r"^\s*Prop: (\S+) -> '(.*)'$", info, re.M),
            re.search(r"^\s*Salt:\s+([0-9a-f]+)$", info, re.M)[1])


def rescue(kernel):
    # Preserve offsets, cpio entry size and normal boot. Disable the two
    # interactive recovery endpoints, leaving Phonewave recovery fastboot.
    start = kernel.find(b"070701")
    while start >= 0:
        cpio = kernel[start:start+5130752]
        if digest(cpio) == RAMDISK:
            break
        start = kernel.find(b"070701", start+1)
    check(start >= 0, "Expected the known embedded ramdisk")
    old = run("cpio", "-i", "--quiet", "--to-stdout", "init", input=cpio)
    check(old and cpio.count(old) == 1, "Invalid init entry")
    new = old
    for pat in (rb"\tmkdir -p /etc/dropbear", rb"\tdropbearmulti dropbear .*",
                rb'\tmark "rescue SSH .*', rb"\t\t\[ -c /dev/ttyGS0 \].*"):
        new, count = re.subn(b"^"+pat+b"$", lambda m: b":".ljust(len(m[0])), new, flags=re.M)
        check(count == 1, "Unexpected rescue code")
    run("sh", "-n", input=new)
    updated = cpio.replace(old, new)
    check(run("cpio", "-i", "--quiet", "--to-stdout", "init", input=updated) == new, "cpio")
    check(len(updated) == len(cpio), "Unexpected size change")
    return kernel[:start] + updated + kernel[start+len(cpio):]


def tree(path):
    return {str(p.relative_to(path)): (p.lstat().st_mode,
            os.readlink(p) if p.is_symlink() else digest(p.read_bytes()) if p.is_file() else None)
            for p in path.rglob("*")}


def build(src, dest, tmp):
    raw = src.read_bytes()
    check(len(raw) == SIZE and digest(raw) == BASE, "Not the lab integration image")
    props, salt = avb(src)
    check(len(props) == 3, "Unexpected boot properties")
    size = struct.unpack_from("<I", raw, 8)[0]
    offset = 4096 + (size+4095)//4096*4096
    kernel = raw[4096:4096+size]
    check(digest(kernel) == KERNEL, "Kernel mismatch")
    kernel = rescue(kernel)
    blocks = struct.unpack_from("<I", raw, offset+1024+36)[0]
    erofs = tmp/"tail.erofs"
    erofs.write_bytes(raw[offset:offset+4096*blocks])
    root = tmp/"root"
    run("fsck.erofs", "--extract="+str(root), erofs)
    folder = root/RELEASE
    x = folder/"libexec"
    run("sha256sum", "--quiet", "-c", "pr.sha256", cwd=x)
    for p in x.iterdir():
        if p.name not in KEEP:
            p.unlink()
    check({p.name for p in x.iterdir()} == KEEP, "Incomplete services")
    system = folder/"systemd/system"
    for d in (system/"multi-user.target.wants", system):
        (d/"pdx234-cam-usb.service").unlink()
    run("sha256sum", "--quiet", "-c", "pr.sha256", cwd=x)
    for p in root.rglob("*"):
        check(not re.search("cam-usb|pr-diag|authorized_keys|ssh_host|[.]pub$|ramp-", p.name), str(p))
        if p.is_file() and not p.is_symlink():
            check(not any(s in p.read_bytes() for s in
                          [b"cam-usb", b"pr-diag", b"BEGIN OPENSSH PRIVATE KEY"]), str(p))
    tail = tmp/"clean.erofs"
    run("mkfs.erofs", "--quiet", "-b4096", "-zlz4hc", "--all-root", "-T0", tail, root)
    check(offset + tail.stat().st_size + 65536 <= SIZE, "Not enough space")
    image = tmp/"boot.img"
    image.write_bytes(raw[:4096]+kernel+raw[4096+size:offset]+tail.read_bytes())
    run("avbtool", "add_hash_footer", "--image", image, "--partition_size", str(SIZE),
        "--partition_name", "boot", "--algorithm", "NONE", "--hash_algorithm", "sha256",
        "--salt", salt, "--rollback_index", "1780272000",
        *[arg for k,v in props for arg in ("--prop", k+":"+v)])
    run("avbtool", "verify_image", "--image", image)
    check(avb(image) == (props, salt) and image.stat().st_size == SIZE, "Footer mismatch")
    out = image.read_bytes()
    check(out[:4096] == raw[:4096] and out[4096:4096+size] == kernel, "Payload mismatch")
    check(out[offset:offset+tail.stat().st_size] == tail.read_bytes(), "Tail mismatch")
    verify = tmp/"verify"
    run("fsck.erofs", "--extract="+str(verify), tail)
    check(tree(root) == tree(verify), "EROFS round trip")
    print("Kernel", digest(kernel))
    print("Flash image", digest(out))
    with dest.open("xb") as f:
        f.write(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as scratch:
        build(args.original.resolve(), args.output, Path(scratch))
