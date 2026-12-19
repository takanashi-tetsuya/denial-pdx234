"""No USB access. Validate the fail-closed installer against emulated tool output."""
import io
import unittest
from unittest.mock import patch
from pathlib import Path
import install


class Flow(unittest.TestCase):
    def setUp(self):
        self.state='android'
        self.log=[]
        self.var={}
        self.path='usb:1-2'
        self.chunks=5
        self.props={'ro.product.model':'XQ-DQ72','ro.boot.slot_suffix':'_a',
                    'ro.build.display.id':'67.2.A.3.178 release-keys','ro.build.version.release':'15',
                    'ro.boot.verifiedbootstate':'orange','ro.boot.flash.locked':'0','sys.boot_completed':'1'}
        self.bat='level: 80\ntemperature: 250\nhealth: 2'
        self.multi=False
        self.confirm=install.PHRASE
        self.port='usb:1-2'
        self.slot='a'
        self.pending=None

    def emulate(self,tool,*args,**kw):
        if tool=='adb':
            if args[0]=='devices':
                return 'List of devices attached\nID\tdevice'+('\nEXTRA\tdevice' if self.multi else '')
            if args[0]=='-d':
                return 'ID' if args[1]=='get-serialno' else self.path
            if args[2]=='reboot':
                self.state='loader'
                return ''
            if args[-1]=='battery':
                return self.bat
            return self.props[args[-1]]
        self.assertEqual(tool,'fastboot')
        serial=install.RESCUE if self.state=='rescue' else 'ID'
        if args[0]=='devices':
            return '' if self.state=='android' else f'{serial} fastboot {self.port}'
        self.assertEqual(args[:2],('-s',serial))
        action=args[2]
        if action=='getvar':
            key=args[3]
            table={'unlocked':'yes','slot-successful:a':'yes','current-slot':self.slot,
                   'partition-size:boot_b':'0x6000000','partition-size:userdata':'0x717daa5000',
                   'product':'Sony Xperia 1 V','partition-type:userdata':'raw',
                   'denial-install':'yes','max-download-size':'0x40000000'}
            return key+': '+self.var.get(key,table[key])+'\nFinished.'
        if action=='flash':
            self.log.append((self.state,args[3],Path(args[4]).name))
            if args[3]=='boot_b':
                self.pending=Path(args[4]).name
            if args[3]=='userdata':
                return "Writing 'userdata'   OKAY\n"*self.chunks
        elif action=='set_active':
            self.slot=args[3]
        elif action=='reboot':
            self.state='rescue' if self.pending=='installer.img' and len(args)==3 else 'loader'
        else:
            self.fail('unexpected command')
        return 'OKAY'

    def execute(self):
        with patch.object(install,'run',self.emulate),patch('sys.stdin',io.StringIO(self.confirm+'\n')),patch('sys.stdout',io.StringIO()):
            install.Installer('adb','fastboot').install()

    def refuse(self):
        with self.assertRaises(SystemExit):
            self.execute()
        self.assertEqual([],self.log)

    def test_exact_order(self):
        self.execute()
        self.assertEqual(self.log, [('loader','boot_b','installer.img'),('rescue','userdata','userdata.img')]+
                         [('rescue','package',Path(p).name) for p in install.FILES]+
                         [('loader','boot_b','provision.img'),('loader','boot_b','boot.img')])

    def test_model(self):
        self.props['ro.product.model']='XQ-DQ54'
        self.refuse()

    def test_power(self):
        self.bat='level: 14\ntemperature: 250\nhealth: 2'
        self.refuse()

    def test_two_phones(self):
        self.multi=True
        self.refuse()

    def test_wrong_port(self):
        self.port='usb:1-3'
        self.refuse()

    def test_unconfirmed(self):
        self.confirm=''
        self.refuse()

    def test_wrong_slot(self):
        self.slot='b'
        self.refuse()

    def test_not_successful(self):
        self.var['slot-successful:a']='no'
        self.refuse()

    def test_locked(self):
        self.var['unlocked']='no'
        self.refuse()

    def test_other_capacity(self):
        self.var['partition-size:userdata']='0x12340000'
        self.refuse()

    def test_wrong_rescue(self):
        self.var['denial-install']='no'
        with self.assertRaises(SystemExit):
            self.execute()
        self.assertEqual([('loader','boot_b','installer.img')],self.log)

    def test_short_upload(self):
        self.chunks=4
        with self.assertRaises(SystemExit):
            self.execute()
        self.assertEqual(2,len(self.log))

    def test_bad_manifest(self):
        with patch.object(install,'digest',return_value='0'*64),self.assertRaises(SystemExit):
            install.verify()


if __name__=='__main__':
    unittest.main()
