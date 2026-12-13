import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "docs", "benchmarks", "history", "refresh_bars.py")


class RefreshBarsTest(unittest.TestCase):
    def test_no_animate_prints_the_four_medians(self):
        r = subprocess.run([sys.executable, SCRIPT, "--no-animate"], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        for before, after in [("401,095", "164,802"), ("241,224", "168,992"),
                              ("154,269", "134,561"), ("89,965", "125,256")]:
            self.assertIn(before, r.stdout)
            self.assertIn(after, r.stdout)
        self.assertIn("189 real refreshes", r.stdout)
        self.assertNotIn("\033", r.stdout)


if __name__ == "__main__":
    unittest.main()
