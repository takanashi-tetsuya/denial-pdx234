"""No USB. Exercise the updater against a fake fastboot process."""
import io
from contextlib import redirect_stdout
import unittest
from unittest.mock import patch
import flash


class Guard(unittest.TestCase):
    def simulate(self, *opts, devices="TEST fastboot", reply="", wrong=None):
        state = {"unlocked": "yes", "current-slot": "b", "slot-successful:b": "yes",
                 "partition-size:boot_b": "0x6000000", "partition-size:userdata": "0x717DAA5000"}
        state.update(wrong or {})
        self.writes = []
        self.ops = []

        def fake(*args, **kwargs):
            self.ops.append(args)
            if args[-1] == "devices":
                return devices
            if args[-2] == "getvar":
                return args[-1]+":  "+state[args[-1]]+"\nFinished. Total time: 0.00s\n"
            self.writes.append(args)
            return "OKAY"

        with patch("sys.argv", ["flash.py", *opts]), patch.object(flash, "run", fake), \
                patch.object(flash, "verify"), patch("builtins.input", return_value=reply), \
                redirect_stdout(io.StringIO()):
            flash.main()

    def test_offline(self):
        self.simulate()
        self.assertEqual(self.ops, [])

    def test_readonly(self):
        self.simulate("--serial", "TEST")
        self.assertFalse(self.writes)

    def test_fail_closed(self):
        for invalid in ({"devices":"TEST fastboot\nOTHER fastboot"}, {"devices": "OTHER fastboot"},
                        {"devices":""}, {"wrong":{"unlocked":"no"}}, {"wrong":{"current-slot":"a"}},
                        {"wrong":{"slot-successful:b":"no"}}, {"wrong":{"partition-size:boot_b":"0x800"}},
                        {"wrong":{"partition-size:userdata":"0x0"}}):
            with self.assertRaises(SystemExit):
                self.simulate("--serial", "TEST", "--write-boot-b", reply="XQ-DQ72 DENIAL boot_b", **invalid)
            self.assertFalse(self.writes)
        with self.assertRaises(SystemExit):
            self.simulate("--serial", "TEST", "--write-boot-b")
        self.assertFalse(self.writes)

    def test_only_boot_b(self):
        self.simulate("--serial", "TEST", "--write-boot-b", reply="XQ-DQ72 DENIAL boot_b")
        self.assertEqual(len(self.writes), 1)
        self.assertEqual(self.writes[0][:-1], ("fastboot", "-s", "TEST", "flash", "boot_b"))


if __name__ == "__main__":
    unittest.main()
