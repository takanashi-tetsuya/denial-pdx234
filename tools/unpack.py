#!/usr/bin/env python3
"""Extract RC1 for inspection and kernel rebuilds. No phone is needed."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess as sp
from flash import verify, require

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("image", type=Path)
parser.add_argument("directory", type=Path)
args = parser.parse_args()
verify(args.image)
raw = args.image.read_bytes()
size = struct.unpack_from("<I", raw, 8)[0]
image = raw[4096:size+4096]
require(hashlib.sha256(image).hexdigest() ==
        "d74a4747bae18e3b17d0372cea8ecd069daa06c01f84c7a602291521b2b27280", "Kernel")
offset = 4096 + (size+4095)//4096*4096
blocks = struct.unpack_from("<I", raw, offset+1024+36)[0]
out = args.directory
out.mkdir(mode=0o700)
(out/"Image").write_bytes(image)
for start, length, dest in [
    (45171424, 5130752, "sdp.cpio"),
    (26784416, 66844, "firmware/qcom/gmu_gen70200.bin"),
    (26707680, 76724, "firmware/qcom/a740_sqe.fw"),
    (26851264, 12088, "firmware/qcom/sm8550/Sony/yodo/a740_zap.mbn"),
]:
    path = out/"inputs"/dest
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(image[start:start+length])
cpio = (out/"inputs/sdp.cpio").read_bytes()
init = sp.check_output(["cpio", "-i", "--quiet", "--to-stdout", "init"], input=cpio)
sp.run(["sh", "-n"], input=init, check=True)
require(b"dropbearmulti dropbear" not in init and b"exec sh -i" not in init and
        b"fastboot /dev/usb-ffs/fastboot" in init, "Recovery entry points")
(out/"init").write_bytes(init)
tail = out/"tail.erofs"
tail.write_bytes(raw[offset:offset+4096*blocks])
sp.run(["fsck.erofs", "--extract="+str(out/"root"), tail], check=True)
board = out/"root/7.3.7-pdx234-p0"
sp.run(["sha256sum", "--quiet", "-c", "pr.sha256"], cwd=board/"libexec", check=True)
require(len(list((board/"kernel").rglob("*.ko.zst"))) == 960, "Unexpected module count")
require(not any("cam-usb" in p.name or "pr-diag" in p.name for p in board.rglob("*")), "Diagnostics")
for item in ("firmware/sony/pdx234/egisap.mbn", "pdx234-dap/libswdap.so", "pdx234-dap/bridge",
             "pdx234-dap/pcm.so", "libexec/pdx234_nci.ko", "libexec/restore-charge-limit",
             "systemd/system/multi-user.target.wants/pdx234-pr-apps.service"):
    require((board/item).is_file(), "Missing "+item)
print("RC1 kernel, rescue init, EROFS, 960 modules and runtime files verified.")
