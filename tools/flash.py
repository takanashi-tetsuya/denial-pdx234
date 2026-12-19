#!/usr/bin/env python3
"""Private XQ-DQ72 update. The default operation is offline verification."""
import argparse
import hashlib
import re
import subprocess
from pathlib import Path

SHA = "543d078a7019bf691164026b2c8f6bf5e04fd56192dc19cc0e1638b3553e40ab"
SIZE = 100663296


def require(ok, why):
    if not ok:
        raise SystemExit(why)


def verify(image):
    require(image.is_file() and not image.is_symlink() and image.stat().st_size == SIZE,
            "Expected a regular 96 MiB boot.img next to this script")
    require(hashlib.sha256(image.read_bytes()).hexdigest() == SHA, "Wrong boot.img digest")


def run(*args, timeout=15):
    try:
        p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        raise SystemExit("Fastboot not available or timed out. Inspect the phone before retrying.")
    require(p.returncode == 0 and "FAILED" not in p.stdout, "Fastboot failed. No automatic retry.")
    return p.stdout


def inspect_device(fb, serial):
    require(re.fullmatch(r"[a-zA-Z0-9._-]+", serial), "Enter the exact bootloader serial")
    require(run(fb, "devices").split() == [serial, "fastboot"], "Connect only the intended phone")

    def var(key):
        out = run(fb, "-s", serial, "getvar", key)
        values = re.findall(r"^(?:\(bootloader\) )?"+re.escape(key)+r":\s*(\S+)\s*$", out, re.M)
        require(len(values) == 1, "Unknown fastboot variable " + key)
        return values[0]

    for k, expected in (("unlocked", "yes"), ("current-slot", "b"), ("slot-successful:b", "yes")):
        require(var(k) == expected, "Unexpected " + k)
    for k, expected in (("partition-size:boot_b", SIZE), ("partition-size:userdata", 0x717DAA5000)):
        value = var(k)
        require(re.fullmatch(r"0[xX][a-fA-F0-9]+", value) and int(value, 16) == expected,
                "Wrong partition layout " + k)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--fastboot", default="fastboot", help="path to Android platform-tools fastboot")
    p.add_argument("--serial", help="serial of your known XQ-DQ72 in bootloader fastboot")
    p.add_argument("--write-boot-b", action="store_true", help="interactive write, requires --serial")
    opt = p.parse_args()
    image = Path(__file__).resolve().with_name("boot.img")
    verify(image)
    print("RC1 image OK", SHA)
    if not opt.serial:
        require(not opt.write_boot_b, "Missing --serial")
        print("Offline check only. No USB operations.")
        return
    inspect_device(opt.fastboot, opt.serial)
    print("Layout OK. Fastboot cannot verify the model, firmware or installed OS.")
    if not opt.write_boot_b:
        print("Read-only device check. No writes.")
        return
    print("ONLY for the existing XQ-DQ72 TW 67.2.A.3.178 / Denial 0.7.5 integration.")
    print("Confirm you have the previous working boot image and have saved your work.")
    confirm = input("Type XQ-DQ72 DENIAL boot_b to overwrite boot_b, or press Enter to cancel: ")
    require(confirm == "XQ-DQ72 DENIAL boot_b", "Cancelled")
    verify(image)
    inspect_device(opt.fastboot, opt.serial)
    run(opt.fastboot, "-s", opt.serial, "flash", "boot_b", str(image), timeout=120)
    print("Fastboot accepted boot_b. No automatic reboot. Run fastboot reboot when ready.")


if __name__ == "__main__":
    main()
