#!/usr/bin/env python3
"""Private offline installer for the unlocked 512 GB Xperia 1 V XQ-DQ72. Linux only."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess as sp
import sys
import time

BASE = Path(__file__).resolve().parent
LOCK = 'd5fdba768052dde942e3b757043a83f0cd2820a5456bb7851988146fa07b5ba8'
RESCUE = '7.3.7-pdx234-p0'
PHRASE = 'ERASE XQ-DQ72 USERDATA'
FILES = [f'packages/{i:02}.pkg.tar.zst' for i in range(43)]


def must(ok, why):
    if not ok:
        raise SystemExit(why)


def log(msg):
    print(time.strftime('%H:%M:%S'), msg, flush=True)


def digest(path):
    must(path.is_file() and not path.is_symlink(), 'Missing or linked file '+path.name)
    h = hashlib.sha256()
    with path.open('rb') as f:
        for part in iter(lambda: f.read(4*1024*1024), b''):
            h.update(part)
    return h.hexdigest()


def verify():
    manifest = BASE/'PAYLOAD.sha256'
    must(digest(manifest) == LOCK and not (BASE/'packages').is_symlink(), 'Payload manifest mismatch')
    names = []
    for line in manifest.read_text().splitlines():
        expected, name = line.split('  ')
        must(digest(BASE/name) == expected, 'Corrupt file '+name)
        names.append(name)
    must(names == ['boot.img','installer.img','provision.img','userdata.img','versions.tsv']+FILES, 'Missing payload')
    log('Verified 3 boot images, sparse root, versions and 43 offline packages.')


def run(*args, timeout=15):
    try:
        result = sp.run(args, text=True, stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.STDOUT, timeout=timeout)
    except (sp.TimeoutExpired, OSError):
        raise SystemExit('Tool unavailable or timed out. Check phone before proceeding.')
    if result.returncode or 'FAILED' in result.stdout:
        # Do not print device identifiers or full ADB output.
        raise SystemExit('Tool failed during '+str(args[3] if len(args)>3 else args[1])+'. No automatic retry.')
    return result.stdout.strip()


class Installer:
    def __init__(self, adb, fastboot):
        self.adb, self.fb = adb, fastboot

    def android(self):
        devices = run(self.adb,'devices').splitlines()
        rows = [l.split() for l in devices if l.strip() and not l.startswith(('List of devices','*'))]
        must(len(rows)==1 and len(rows[0])==2 and rows[0][1]=='device', 'Connect just one authorized Android via USB.')
        self.serial = rows[0][0]
        must(re.fullmatch(r'[A-Za-z0-9_-]+',self.serial) and run(self.adb,'-d','get-serialno')==self.serial, 'USB only')
        self.port = run(self.adb,'-d','get-devpath')
        must(re.fullmatch(r'usb:\d+-[\d.]+',self.port), 'Need a Linux USB connection')
        def shell(*a):
            return run(self.adb,'-s',self.serial,'shell','-T',*a)
        for key, value in [('ro.product.model','XQ-DQ72'),('ro.boot.slot_suffix','_a'),
                           ('ro.build.display.id','67.2.A.3.178 release-keys'),('ro.build.version.release','15'),
                           ('ro.boot.verifiedbootstate','orange'),('ro.boot.flash.locked','0'),('sys.boot_completed','1')]:
            must(shell('getprop',key)==value, 'Unexpected Android property '+key)
        bat = dict(re.findall(r'^\s*(level|temperature|health): (-?\d+)\s*$',shell('dumpsys','battery'),re.M))
        must(bat.get('health')=='2' and 45<=int(bat.get('level','0'))<=100 and 100<=int(bat.get('temperature','0'))<400,
             'Check battery level, temperature or health')
        must(not run(self.fb,'devices'), 'Disconnect other Fastboot devices')
        log('Sony Android 15 A, XQ-DQ72 67.2.A.3.178 unlocked. Battery '+bat['level']+'%.')

    def wait(self, ident, timeout):
        end = time.monotonic()+timeout
        while time.monotonic()<end:
            rows = run(self.fb,'devices','-l').splitlines()
            if rows:
                parts = rows[0].split()
                must(len(rows)==1 and parts[:2]==[ident,'fastboot'] and self.port in parts[2:],
                     'Wrong phone, USB port or Fastboot mode. Stopped.')
                self.ident = ident
                return
            time.sleep(1)
        raise SystemExit('Fastboot did not appear. Inspect the phone, do not restart the installation blindly.')

    def cmd(self,*args,timeout=15):
        return run(self.fb,'-s',self.ident,*args,timeout=timeout)

    def var(self,key):
        data = self.cmd('getvar',key)
        values = re.findall(r'^(?:\(bootloader\) )?'+re.escape(key)+r':[ \t]*([^\r\n]+)$',data,re.M)
        must(len(values)==1,'Unsupported variable '+key)
        return values[0].strip()

    def bootloader(self,slot,timeout=150):
        self.wait(self.serial,timeout)
        must(self.var('unlocked')=='yes' and self.var('slot-successful:a')=='yes' and self.var('current-slot')==slot,
             'Unexpected bootloader or slot state')
        must(int(self.var('partition-size:boot_b'),0)==100663296 and int(self.var('partition-size:userdata'),0)==0x717daa5000,
             'Wrong partition layout')
        log('Checked hardware Fastboot, slot '+slot+', A successful, 512 GB layout.')

    def rescue(self):
        self.wait(RESCUE,180)
        must(self.var('product')=='Sony Xperia 1 V' and self.var('denial-install')=='yes' and
             self.var('current-slot')=='b' and self.var('partition-type:userdata')=='raw' and
             int(self.var('partition-size:userdata'),0)==0x717daa5000 and
             int(self.var('max-download-size'),0)==1<<30, 'Unexpected rescue Fastboot')
        log('Confirmed Denial rescue on B. Writing shared userdata now. Keep USB connected.')

    def boot(self,image):
        must(self.ident==self.serial and image in ('installer.img','provision.img','boot.img'),'Invalid boot target')
        log('Writing boot_b from '+image)
        self.cmd('flash','boot_b',BASE/image,timeout=90)
        if image=='installer.img':
            self.cmd('set_active','b')
        must(self.var('current-slot')=='b','B not selected')
        self.cmd('reboot')

    def install(self):
        original = (self.serial, self.port) if hasattr(self, 'serial') else None
        self.android()
        must(not original or original == (self.serial, self.port), 'Phone changed during preparation')
        print('WARNING: replaces boot_b and ERASES shared userdata for BOTH slots. No backup.')
        print('Type '+PHRASE+' to continue: ',end='',flush=True)
        must(sys.stdin.readline().rstrip('\r\n')==PHRASE,'Cancelled')
        must(run(self.adb,'-d','get-serialno')==self.serial and run(self.adb,'-d','get-devpath')==self.port,'Device changed')
        run(self.adb,'-s',self.serial,'reboot','bootloader')
        self.bootloader('a')
        self.boot('installer.img')
        self.rescue()
        data = self.cmd('flash','userdata',BASE/'userdata.img',timeout=1600)
        count = len(re.findall(r"Writing 'userdata'\s+OKAY",data))
        must(count==5,'Expected 5 sparse writes. Inspect before proceeding.')
        log('5/5 sparse writes acknowledged. Sending offline packages.')
        for i,name in enumerate(FILES,1):
            self.cmd('flash','package',BASE/name,timeout=180)
            if i%5==0 or i==43:
                log(f'Packages {i}/43')
        self.cmd('reboot','bootloader')
        self.bootloader('b')
        self.boot('provision.img')
        log('Applying and verifying packages on phone. Let it return to Fastboot automatically.')
        self.bootloader('b',1050)
        self.boot('boot.img')
        log('Final image sent. Verify that the first-run screen appears on the phone.')


def main():
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true',help='Read Android state only')
    mode.add_argument('--install',action='store_true',help='Destructive, requires confirmation')
    p.add_argument('--adb',default='adb')
    p.add_argument('--fastboot',default='fastboot')
    a = p.parse_args()
    verify()
    if a.install or a.check:
        must(sys.platform.startswith('linux'),'Linux only')
        device = Installer(a.adb,a.fastboot)
        if a.install:
            device.install()
        else:
            device.android()


if __name__=='__main__':
    main()
